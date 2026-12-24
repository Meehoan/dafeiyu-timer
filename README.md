# 大肥鱼番茄钟 · 1.0.1

一只陪你认真工作、休息时在桌面上散步的鲸鱼娘桌宠。小巧、本地运行、不联网。

**项目改编与维护：西顾（[Meehoan](https://github.com/Meehoan)）**。产品构思、体验和验证由西顾主导，工程实现与测试由 OpenAI Dot 协助。基于 [Dorodoro](https://github.com/PyromancerBoom/dorodoro)（Priyansh）改编，角色动画来自 [dsh-pet](https://github.com/PC2005-cloud/dsh-pet)，并非 DeepSeek 官方产品。

**占用内存极低 · 可爱动画与互动台词 · 免费、免安装、完全离线。** 没有常驻大模型、账号、广告或联网服务。用户在 Windows 任务管理器观察到两个进程合计约 30.9 MB；另一次独立实测约 47 MiB。实际占用随设备及系统状态变化。

## 可爱的小动作与台词

<table>
  <tr>
    <td align="center"><img src="docs/previews/happy.gif" width="230" alt="点击后的开心跃动"><br>开心跃动</td>
    <td align="center"><img src="docs/previews/tickle.gif" width="230" alt="点击后的挠痒笑"><br>挠痒咯咯笑</td>
  </tr>
</table>

<table>
  <tr>
    <td align="center"><img src="docs/previews/focus.png" width="180" alt="专注台词"><br>专注中</td>
    <td align="center"><img src="docs/previews/break.png" width="180" alt="休息台词"><br>休息时</td>
    <td align="center"><img src="docs/previews/complete.png" width="180" alt="完成台词"><br>完成一轮</td>
  </tr>
</table>

<table>
  <tr>
    <td align="center"><img src="docs/previews/walking.gif" width="660" alt="休息散步，左右折返"><br>休息时沿屏幕底部散步</td>
  </tr>
</table>

*以上是使用实际程序素材、台词及动画节奏在干净背景上的演示渲染；点击仅展示角色区域。角色原型：上善无形；形象：ZipZipPipe；动画：[dsh-pet](https://github.com/PC2005-cloud/dsh-pet)。演示素材遵循 CC BY-NC-SA 4.0，详见[演示署名](docs/previews/README.md)。*

## 下载与使用

从本仓库 Releases 选择 Windows x64 免安装 ZIP，解压整个压缩包，运行 `DaFeiYuTimer.exe`。如果已打开体验版，请先在旧版面板中退出，再启动正式版。无需另外安装 Python。程序未经代码签名；如果系统拦截或对来源有疑虑，请勿运行，先核对仓库和 SHA-256。

- 左键单击大肥鱼：播放互动动画和台词，不弹出控制面板。
- 右键单击大肥鱼：打开或关闭控制面板，不触发互动。
- 拖动桌宠：移动位置。拖动本身不会触发点击动画。
- 25 分钟专注、5 分钟休息为默认值，可设为 1–180 分钟。
- 暂停/继续、重置、静音、休息时散步开关；完成后庆祝，休息结束回到原位。
- 默认置顶、无边框、透明背景；再次启动会自动退出，避免重复桌宠。
- 统计今日及累计完成的专注时间。无连续自动开始下一轮。

实测平台为 Windows 11 x64 / Python 3.12；不保证旧版 Windows 或所有多屏、缩放配置。散步以主屏幕为基准。反馈问题时可以提供版本、系统和复现步骤，无需上传私人配置或日志。

## 隐私

无需注册、账号、API Key 或外部服务；运行时不发起网络连接、不采集遥测、不上传数据。详见 [PRIVACY.md](PRIVACY.md)。

## 从源码运行与构建

在 Windows 11 x64 安装 Python 3.12（包括 Tkinter），进入源码目录：

```powershell
python dorodoro.py
python -m unittest discover -v
```

打包仅需 PyInstaller，建议隔离虚拟环境：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --windowed --onefile --name DaFeiYuTimer --add-data "pets;pets" --add-data "LICENSE;." --add-data "licenses;licenses" --add-data "THIRD_PARTY_NOTICES.md;." dorodoro.py
```

生成的 exe 在 `dist/`，发布时须配套代码许可证、素材许可证及署名文件。

## 授权与致谢

- 程序代码：[MIT](LICENSE)。原始代码来自 [Dorodoro](https://github.com/PyromancerBoom/dorodoro/tree/6f15a58004f5768dfcfd8309c1b09471207883d3)（Priyansh），保留原版权声明。
- 44 张鲸鱼娘派生 PNG：**[CC BY-NC-SA 4.0](pets/dafeiyu/CC-BY-NC-SA-4.0.txt)**，限非商业使用、署名、相同方式共享；不得商业化。它们不是 MIT 许可，也不由本项目主张原角色的所有权。程序和素材的授权分别适用。
- 原型「溟月」：[上善无形](https://space.bilibili.com/4456176)；DeepSeek 女仆鲸鱼娘设计：[ZipZipPipe](https://space.bilibili.com/4168597)。[原授权声明](https://www.bilibili.com/opus/1247156596114456581)。
- 原动画项目：[PC2005-cloud/dsh-pet](https://github.com/PC2005-cloud/dsh-pet)；源树 `41adc398ee51c7cd966e01f8d97a906c7a363199`。抽帧、裁切、缩放、清理低透明度背景、运行时镜像并调整播放时长。详细素材出处见 [ASSET_CREDITS.txt](pets/dafeiyu/ASSET_CREDITS.txt) 与 [CLICK-ASSET-CREDITS.txt](pets/dafeiyu/CLICK-ASSET-CREDITS.txt)。

二创与再发布须保留原作者、来源、许可证和修改说明；不表示上游作者或 DeepSeek 为本项目背书。包含这些非商业素材的完整成品不能作为无商业限制的开源软件整体宣传。
