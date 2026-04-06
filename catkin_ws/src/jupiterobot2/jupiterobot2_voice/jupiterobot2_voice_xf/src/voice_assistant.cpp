/*
* 语音合成（Text To Speech，TTS）技术能够自动将任意文字实时转换为连续的
* 自然语音，是一种能够在任何时间、任何地点，向任何人提供语音信息服务的
* 高效便捷手段，非常符合信息时代海量数据、动态更新和个性化查询的需求。
*/

#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <unistd.h>

#include "jupiterobot2_voice_xf/qtts.h"
#include "jupiterobot2_voice_xf/msp_cmn.h"
#include "jupiterobot2_voice_xf/msp_errors.h"

#include "ros/ros.h"
#include "std_msgs/String.h"

#include <algorithm>
#include <cctype>
#include <map>
#include <thread>
#include <atomic>
#include <chrono>

/* wav音频头部格式 */
typedef struct _wave_pcm_hdr
{
	char            riff[4];                // = "RIFF"
	int		size_8;                 // = FileSize - 8
	char            wave[4];                // = "WAVE"
	char            fmt[4];                 // = "fmt "
	int		fmt_size;		// = 下一个结构体的大小 : 16

	short int       format_tag;             // = PCM : 1
	short int       channels;               // = 通道数 : 1
	int		samples_per_sec;        // = 采样率 : 8000 | 6000 | 11025 | 16000
	int		avg_bytes_per_sec;      // = 每秒字节数 : samples_per_sec * bits_per_sample / 8
	short int       block_align;            // = 每采样点字节数 : wBitsPerSample / 8
	short int       bits_per_sample;        // = 量化比特数: 8 | 16

	char            data[4];                // = "data";
	int		data_size;              // = 纯数据长度 : FileSize - 44 
} wave_pcm_hdr;

/* 默认wav音频头部数据 */
wave_pcm_hdr default_wav_hdr = 
{
	{ 'R', 'I', 'F', 'F' },
	0,
	{'W', 'A', 'V', 'E'},
	{'f', 'm', 't', ' '},
	16,
	1,
	1,
	16000,
	32000,
	2,
	16,
	{'d', 'a', 't', 'a'},
	0  
};
/* 文本合成 */
int text_to_speech(const char* src_text, const char* des_path, const char* params)
{
	int          ret          = -1;
	FILE*        fp           = NULL;
	const char*  sessionID    = NULL;
	unsigned int audio_len    = 0;
	wave_pcm_hdr wav_hdr      = default_wav_hdr;
	int          synth_status = MSP_TTS_FLAG_STILL_HAVE_DATA;

	if (NULL == src_text || NULL == des_path)
	{
		printf("params is error!\n");
		return ret;
	}
	fp = fopen(des_path, "wb");
	if (NULL == fp)
	{
		printf("open %s error.\n", des_path);
		return ret;
	}
	/* 开始合成 */
	sessionID = QTTSSessionBegin(params, &ret);
	if (MSP_SUCCESS != ret)
	{
		printf("QTTSSessionBegin failed, error code: %d.\n", ret);
		fclose(fp);
		return ret;
	}
	ret = QTTSTextPut(sessionID, src_text, (unsigned int)strlen(src_text), NULL);
	if (MSP_SUCCESS != ret)
	{
		printf("QTTSTextPut failed, error code: %d.\n",ret);
		QTTSSessionEnd(sessionID, "TextPutError");
		fclose(fp);
		return ret;
	}
	printf("正在合成 ...\n");
	fwrite(&wav_hdr, sizeof(wav_hdr) ,1, fp); //添加wav音频头，使用采样率为16000
	while (1) 
	{
		/* 获取合成音频 */
		const void* data = QTTSAudioGet(sessionID, &audio_len, &synth_status, &ret);
		if (MSP_SUCCESS != ret)
			break;
		if (NULL != data)
		{
			fwrite(data, audio_len, 1, fp);
		    wav_hdr.data_size += audio_len; //计算data_size大小
		}
		if (MSP_TTS_FLAG_DATA_END == synth_status)
			break;
		printf(">");
		usleep(150*1000); //防止频繁占用CPU
	}
	printf("\n");
	if (MSP_SUCCESS != ret)
	{
		printf("QTTSAudioGet failed, error code: %d.\n",ret);
		QTTSSessionEnd(sessionID, "AudioGetError");
		fclose(fp);
		return ret;
	}
	/* 修正wav文件头数据的大小 */
	wav_hdr.size_8 += wav_hdr.data_size + (sizeof(wav_hdr) - 8);
	
	/* 将修正过的数据写回文件头部,音频文件为wav格式 */
	fseek(fp, 4, 0);
	fwrite(&wav_hdr.size_8,sizeof(wav_hdr.size_8), 1, fp); //写入size_8的值
	fseek(fp, 40, 0); //将文件指针偏移到存储data_size值的位置
	fwrite(&wav_hdr.data_size,sizeof(wav_hdr.data_size), 1, fp); //写入data_size的值
	fclose(fp);
	fp = NULL;
	/* 合成完毕 */
	ret = QTTSSessionEnd(sessionID, "Normal");
	if (MSP_SUCCESS != ret)
	{
		printf("QTTSSessionEnd failed, error code: %d.\n",ret);
	}

	return ret;
}

std::string to_string(int val)
{
	char buf[20];
	sprintf(buf, "%d", val);
	return std::string(buf);
}

// helper: lowercase a string
static std::string to_lower(const std::string &s)
{
	std::string out = s;
	std::transform(out.begin(), out.end(), out.begin(), [](unsigned char c){ return std::tolower(c); });
	return out;
}

// helper: case-insensitive contains
static bool icontains(const std::string &haystack, const std::string &needle)
{
	if (needle.empty()) return true;
	std::string h = to_lower(haystack);
	std::string n = to_lower(needle);
	return h.find(n) != std::string::npos;
}

// global inactivity tracker (ms since epoch). 0 means idle/no timer running.
static std::atomic<long long> last_activity_ms(0);

static inline long long now_ms()
{
	return std::chrono::duration_cast<std::chrono::milliseconds>(
		std::chrono::steady_clock::now().time_since_epoch()).count();
}

// global TTS params
static const char* g_session_begin_params = "voice_name = xiaoyan, text_encoding = utf8, sample_rate = 16000, speed = 50, volume = 50, pitch = 50, rdn = 2";
static const char* g_filename = "tts_sample.wav";

// Helper: synthesize text and play it (non-blocking regarding ROS callbacks)
static void synth_and_play(const char* text)
{
	int ret = text_to_speech(text, g_filename, g_session_begin_params);
	if (MSP_SUCCESS != ret)
	{
		printf("text_to_speech failed, error code: %d.\n", ret);
		return;
	}
	// play the generated file; popen is fine here as used previously
	popen("play tts_sample.wav","r");
	// small sleep to allow playback to start; keep short
	std::this_thread::sleep_for(std::chrono::milliseconds(500));
}

// wakeup publisher and ready flag (set in main)
static ros::Publisher g_wakeup_pub;
static std::atomic<bool> g_wakeup_ready(false);

void voiceWordsCallback(const std_msgs::String::ConstPtr& msg)
{
	char cmd[2000];
	const char* text;

	std::cout<<"I heard :"<<msg->data.c_str()<<std::endl;

	std::string dataString = msg->data;
	// make decisions using case-insensitive contains and keyword sets
	std::string q = to_lower(dataString);

	// common question -> answer map (lowercase keys are checked with contains)
	std::map<std::string, std::string> canned = {
		{"who are", "I'm Enoch, you can call me Marcellin."},
		{"what is your name", "I'm Enoch, you can call me Marcellin."},
		{"how old", "I'm 30 years old."},
		{"age", "I'm 30 years old."},
		{"can you", "Sure — I can speak, answer simple questions, and help control the robot."},
		{"what can you do", "I can speak, answer simple questions, and help control the robot."},
		{"time", "TIME_QUERY"}, // special token handled below
		{"hello", "Hello! How can I help?"},
		{"hi", "Hi there!"},
		{"thanks", "You're welcome."},
		{"thank you", "You're welcome."},
		{"turn on", "I can forward that command to the robot if you ask me to."},
		{"turn off", "I can forward that command to the robot if you ask me to."},

		// supermarket / friendly conversation examples
		{"supermarket", "Oh, you're going to the supermarket — what will you buy?"},
		{"grocery", "Groceries are fun. Do you need any recommendations?"},
		{"buy milk", "Milk is on aisle 3. Do you want whole or skim?"},
		{"buy bread", "Fresh bread is often near the bakery section. Would you like a sandwich loaf or a baguette?"},
		{"what are you buying", "I'm just picking up a few things — milk, bread, and some fruit. What about you?"},
		{"can i help", "Thanks! If you could pick up some apples, that'd be great."},
		{"nice to meet you", "Nice to meet you too! What's your name?"},
		{"what's your name", "I'm Enoch, you can call me Marcellin."},
		{"let's be friends", "I'd like that. We can chat while we shop."},
		{"favorite snack", "I enjoy fruit — apples and bananas are easy and tasty."},
		{"recommend", "If you like snacks, try some mixed nuts or a fresh pastry from the bakery."},
		{"how are you", "I'm doing well, thank you — ready to help you shop."},
		{"where is the milk", "Milk is usually in the refrigerated section near dairy. Look for aisle signs."},
		{"do you like apples", "Yes, apples are great. They're crunchy and healthy."},
		{"see you", "See you later! Have a great shopping trip."},
		{"bye", "Goodbye! Take care."},
		{"thanks for your help", "You're welcome — happy to help."},
		{"i am hungry", "Maybe grab a snack — the deli usually has quick options."},
		{"what should i buy", "If you need a quick meal, pick up some pasta and a jar of sauce."},
		{"do you live nearby", "I don't have a home like people do, but I'm here to help whenever you need."},
		{"can we be friends", "Yes — I'm happy to be your shopping companion."},
		{"you are friendly", "Thank you — I try my best."},

	};

	bool matched = false;
	for (const auto &p : canned) {
		if (icontains(q, p.first)) {
			if (p.second == "TIME_QUERY") {
				// handle time specially below
				matched = true;
				break;
			}
			text = p.second.c_str();
			std::cout << "Reply: " << text << std::endl;
			matched = true;
			break;
		}
	}

	if (!matched && icontains(q, "who") && icontains(q, "you")) {
		char nameString[100] = "I'm Enoch, you can call me Marcellin.";
		text = nameString;
		matched = true;
	}

	if (!matched && icontains(q, "how") && icontains(q, "old")) {
		char ageString[100] = "I'm 30 years old.";
		text = ageString;
		matched = true;
	}

	if (!matched && icontains(q, "can") && icontains(q, "do")) {
		char helpString[100] = "Sure, I can do many things — try asking me to play audio or ask about the time.";
		text = helpString;
		matched = true;
	}

	if (!matched && icontains(q, "time"))
	{
		//获取当前时间
		struct tm *ptm; 
		long ts; 

		ts = time(NULL); 
		ptm = localtime(&ts); 
		std::string timeStr = "it is " + to_string(ptm-> tm_hour) + " hours and " + to_string(ptm-> tm_min) + " minutes.";
		// keep buffer-sized safe copy
		static char timeString[64];
		snprintf(timeString, sizeof(timeString), "%s", timeStr.c_str());
		text = timeString;
		std::cout << "Reply: " << text << std::endl;
	}
	else if (!matched)
	{
		// fallback: speak back what was heard
		text = msg->data.c_str();
		std::cout << "Fallback reply (echo): " << text << std::endl;
	}

	// mark activity: reset the inactivity timer so the monitor thread waits another 20s
	last_activity_ms.store(now_ms());

	// synthesize and play reply
	printf("starting ...\n");
	synth_and_play(text);
	printf("Completed\n");

	// publish wakeup so the recognizer (iat_publish) restarts listening
	if (g_wakeup_ready.load()) {
		std_msgs::String wakeMsg;
		wakeMsg.data = "Wake";
		g_wakeup_pub.publish(wakeMsg);
		std::cout << "Published wakeup to keep recognizer active." << std::endl;
	}
}

void toExit()
{
	printf("按任意键退出 ...\n");
	getchar();
	MSPLogout(); //退出登录
}

int main(int argc, char* argv[])
{
	int         ret                  = MSP_SUCCESS;
	const char* login_params         = "appid = 2debcb39, work_dir = .";//登录参数,appid与msc库绑定,请勿随意改动
	/*
	* rdn:           合成音频数字发音方式
	* volume:        合成音频的音量
	* pitch:         合成音频的音调
	* speed:         合成音频对应的语速
	* voice_name:    合成发音人
	* sample_rate:   合成音频采样率
	* text_encoding: 合成文本编码格式
	*
	*/
	//const char* session_begin_params = "voice_name = xiaoyan, text_encoding = utf8, sample_rate = 16000, speed = 50, volume = 50, pitch = 50, rdn = 2";
	//const char* filename             = "tts_sample.wav"; //合成的语音文件名称
	//const char* text                 = "科大讯飞作为智能语音技术提供商，在智能语音技术领域有着长期的研究积累，并在中文语音合成、语音识别、口语评测等多项技术上拥有技术成果。科大讯飞是我国以语音技术为产业化方向的国家863计划产业化基地。"; //合成文本

	/* 用户登录 */
	ret = MSPLogin(NULL, NULL, login_params);//第一个参数是用户名，第二个参数是密码，第三个参数是登录参数，用户名和密码可在http://www.xfyun.cn注册获取
	if (MSP_SUCCESS != ret)
	{
		printf("MSPLogin failed, error code: %d.\n", ret);
		//goto exit ;//登录失败，退出登录
		toExit();
	}
	printf("\n###########################################################################\n");
	printf("## 语音合成（Text To Speech，TTS）技术能够自动将任意文字实时转换为连续的 ##\n");
	printf("## 自然语音，是一种能够在任何时间、任何地点，向任何人提供语音信息服务的  ##\n");
	printf("## 高效便捷手段，非常符合信息时代海量数据、动态更新和个性化查询的需求。  ##\n");
	printf("###########################################################################\n\n");
	
	ros::init(argc, argv, "VoiceAssistant");
	ros::NodeHandle n;
	ros::Subscriber sub = n.subscribe("voiceWords", 1000, voiceWordsCallback);

	// advertise wakeup topic so we can trigger the recognizer after replying
	g_wakeup_pub = n.advertise<std_msgs::String>("voiceWakeup", 10);
	g_wakeup_ready.store(true);

	// start background monitor thread that announces "Done listening" after 20s of inactivity
	std::thread monitorThread([](){
		const long long window_ms = 20000; // 20 seconds
		while (ros::ok()) {
			long long t = last_activity_ms.load();
			if (t > 0) {
				long long delta = now_ms() - t;
				if (delta >= window_ms) {
					// announce done and clear timer
					const char* done_msg = "Done listening.";
					std::cout << "Inactivity detected: announcing done." << std::endl;
					synth_and_play(done_msg);
					// clear to avoid repeated announcements; new messages will set it again
					last_activity_ms.store(0);
				}
			}
			std::this_thread::sleep_for(std::chrono::milliseconds(250));
		}
	});
	monitorThread.detach();

	ros::spin();

exit:
	printf("按任意键退出 ...\n");
	getchar();
	MSPLogout(); //退出登录

	return 0;
}

