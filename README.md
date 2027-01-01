# Sequence

**网易云音乐 Windows 播放助手** · 让一张歌单里的每首歌都有机会被听见。

## [↓ 下载 Windows x64 便携版](https://github.com/airasuki/Sequence/releases/latest/download/Sequence-Windows-x64.zip)

解压整个 ZIP，打开 **Sequence.exe**。保留旁边的 `_internal` 文件夹。无需安装 Python 或单独下载组件。请先安装网易云音乐 Windows 客户端。

[版本说明](https://github.com/airasuki/Sequence/releases/latest) · [反馈问题](https://github.com/airasuki/Sequence/issues) · [原项目 BetterPlayList](https://github.com/NeonXi/BetterPlayList)

![Sequence 自定义壁纸展示，歌单编号已替换](docs/overview.png)

*自定义壁纸效果展示，歌单编号已替换。下载包使用内置风景背景。*

## [4.3.1 更新说明](https://github.com/airasuki/Sequence/releases/tag/v4.3.1)

- 网易云切歌时，Sequence 不再补发播放指令，避免刚开始的下一首被跳过。
- 手动收进托盘后，换歌和重新连接都不会自动弹出窗口。点击托盘图标即可恢复。
- 手动收起或已识别到歌曲时，取消等待中的启动播放请求。

升级前请从托盘退出旧版。更换安装目录后，已开启启动联动的用户请重新选择一次联动模式，以更新启动路径。

## 为什么做这个工具

收藏了上千首歌，每天只听几十首。每次都从头随机，很容易反复听到熟悉的几首。Sequence 会保存每张歌单的收听进度。假设歌单有 2,000 首，今天有 50 首达到有效收听条件，明天使用「全量随机」重新洗牌时，就从剩余 1,950 首中选。

**写入播放队列不会直接算作已听。** 默认播放满 30 秒或达到歌曲时长的一半即计入，可在设置中调整。统计从本机开始记录时算起。

## 第一次使用

1. 打开网易云音乐，选择顺序播放。打开 Sequence，点「导入歌单」，选择当前队列、公开歌单链接或「读取我的歌单」。
2. 选择「全量随机」，检查「播放队列」。重新洗牌保留本轮进度。
3. 点「写入网易云」。选「接下来播放」保留已有队列，选「替换并播放」会清空当前播放队列再开始播放。**两者都不更改收藏歌单的原始顺序。**
4. 让 Sequence 留在托盘记录进度。切换歌单或重新洗牌后，如需同步新顺序，请再次写入。「自动轮换」只生成下一轮候选。

只想听一首时可以直接点歌名。首页「继续播放」只请求当前曲目。切歌时由网易云接续，按整张预览顺序播放请用「写入网易云」。手动收起后，点击托盘图标或再次打开应用可恢复窗口。

| 播放模式 | 选歌方式 |
| --- | --- |
| 全量随机 | 本轮已完成的歌曲不再进入候选，跨天保留进度 |
| 均衡随机 | 收听次数较少的歌曲更容易排在前面 |
| 历史回溯 | 优先安排很久没听的歌 |
| 自由随机 | 忽略历史记录，重新打乱歌单 |
| 智能随机 | 综合考虑次数与时间间隔 |

支持歌手间隔、近期歌曲后置、跨歌单冷却、播放统计、自定义壁纸、界面闲置淡化和启动联动。开启「跟随网易云」或「双向联动」会添加当前用户的登录启动项。彻底退出托盘程序会停止监听，卸载、移动软件前请切回独立启动。

## 数据与兼容性

- 歌单缓存、收听记录、设置和壁纸副本保存在本机 `%LOCALAPPDATA%\SequenceMusic`。首次启动会尝试读取本机网易云播放队列。「读取我的歌单」通过上游模块读取本机网易云登录状态，向网易云请求账号歌单。请勿分享本机数据文件或登录凭证。
- 优先使用 Windows 媒体会话。无法读取时，根据网易云窗口标题与音频活动估算。静音、拖动、曲名相同或歌手信息不匹配可能导致漏记。软件退出时不会继续统计。
- 批量写入沿用 BetterPlayList 的第三方桥接组件，会将 DLL 加载到网易云进程。组件和本便携包均未签名，客户端升级、安全软件或歌曲权限可能影响写入。首次建议用少量歌曲验证。公开版尚未完成各版本实机写入测试。
- 本项目与网易云音乐官方无隶属关系，不提供音源或绕过付费权限。请尊重原作者的使用说明，仅供学习交流。

## 特别感谢

Sequence 的起点是 **[NeonXi](https://github.com/NeonXi) 的 [BetterPlayList](https://github.com/NeonXi/BetterPlayList)**。原作者已经实现了从网易云获取歌单、处理大型歌单、向桌面客户端批量写入歌曲和核对队列的关键工作。Sequence 直接复用了其中的接口和客户端交互模块。感谢 NeonXi 公开代码、解释实现细节，并为后续开发提供了可用的基础。欢迎到原仓库为作者点 Star。

在此基础上，Sequence 增加了基于有效收听的跨轮次记录、五种选歌方式、统计页面、系统联动和全新的 Qt Quick 界面。也感谢 [Enkianssus / awoo-connectors](https://github.com/Enkianssus/awoo-connectors) 的桥接工作，以及上游提到的 AwooMusicBot（嗷呜点歌机）。[依赖来源与许可说明](THIRD_PARTY.md)

## 从源码运行（开发者）

Windows x64、Python 3.12，使用独立虚拟环境。普通用户直接下载页面顶部的便携版即可。

```powershell
git clone --recurse-submodules https://github.com/airasuki/Sequence.git
cd Sequence
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

运行 `python -m unittest -v` 执行测试，运行 `.\build.ps1` 构建便携包。

