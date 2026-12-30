# 摩天轮自动装配 · R01

**BB-1489　·　#6598　·　林记　·　Blender 5.3.1**

> **版权与授权**　本项目由林记为爪寻订单 #6598 制作。本仓库供订单核验和按约使用，未另行授予开源许可。订单以外的使用请先核实授权。[查看授权范围与版本凭据](rights/README.md)

[主片 1080p](FW6598/07_output/FW6598_1080p24.mp4)　|　[轻量预览](FW6598/08_preview/shots/SH01_review.mp4)　|　[独立气流演示](FW6598/08_preview/study/FW6598_FLOW_study_1080p24.mp4)　|　[完整技术包](https://github.com/webxiaoqi/bb1489-fw6598-r01/releases)　|　[工程说明](FW6598/README.md)

![主片首、中、尾三帧。四块支脚落位，双轮圈逐步闭合，十二个座舱随轮体试转。](FW6598/08_preview/shots/SH01_contact.png)

一段连续镜头记录整机装配。镜头从底座移向主轴，随后后退并绕行，展示辐条、轮圈与十二个编号座舱的安装。最后轮体试转 60°，座舱保持竖直。

| 内容 | 时序与规格 | 对照资料 |
|---|---|---|
| SH01 自动装配 | 28 秒，672 帧，1920 × 1080，24 fps，无声 | [主工程](FW6598/01_project/FW6598.blend) · [同帧复核](FW6598/08_preview/shots/SH01_check.png) |
| FLOW 固定座舱气流 | 4 秒，96 帧，1920 × 1080，24 fps，无声 | [气流工程](FW6598/01_project/FW6598_flow.blend) · [同帧复核](FW6598/08_preview/shots/FLOW_check.png) |

主片按 28 秒计时。气流实验用于展示 01 号座舱外部流动，单独求解，不参与主轮驱动，不另计时。

## 如何取回文件

**只看成片或编辑工程**　点击页面上方的视频文件，在 GitHub 文件页选择下载。要离线查看或编辑，在仓库首页选 **Code → Download ZIP**，解压后打开 `FW6598/08_preview/index.html`。两份可编辑工程、96 份 VDB、96 份 UNI、四种 Sculta 零件、核对材料和成片都在仓库中。请保留 01_project 与 03_cache 的相对位置。

**包含逐帧图的完整交付**　完整技术 ZIP 另外包含 768 张 16 位 RGB PNG。GitHub 的源码 ZIP 和 Git 克隆均不含这批原生图序。完整资料位于 [Releases](https://github.com/webxiaoqi/bb1489-fw6598-r01/releases) 的 `r01.1`，共 61 个连续分卷。这些分卷原样连接后得到原始 ZIP，无需重新压缩。

### 自动下载与校验

在解压后的仓库根目录找到 [fetch.py](fetch.py) 与 [restore.py](restore.py)。需要 Python 3.10 或以上版本，仅使用标准库。下载时预留 7 GiB，保留并解压技术 ZIP 时建议预留 13 GiB。

有仓库访问权限且已登录 GitHub CLI 的用户可运行以下命令。草稿阶段仅具有相应权限的账号可以读取附件。

~~~text
python fetch.py --gh
~~~

若此版本已对接收方开放匿名下载，可直接执行 `python fetch.py`。脚本会逐卷校验，生成 `restore/BB1489_FW6598_R01_Technical.zip`。下载中断可重复运行，已校验完成的分卷会被复用。可用 `--dest` 指定另一个空目录，或用 `--jobs 1` 减少并发。

### 手动下载与离线合并

从同一版本下载 .001 至 .061 到同一个文件夹。命令中的路径换成实际存放分卷的文件夹。无需网络或额外 Python 库。

~~~text
python restore.py "packages"
~~~

[还原说明](还原说明.md)　·　[逐卷 SHA-256](parts.sha256)　·　[各卷长度与偏移量](parts.json)　·　[整包校验](BB1489_FW6598_R01_Technical.zip.sha256)

| 完整 ZIP 核对项 | 应有结果 |
|---|---|
| 文件名 | `BB1489_FW6598_R01_Technical.zip` |
| 大小 | 6,087,434,658 字节，约 5.67 GiB |
| SHA-256 | `fb28c9fb9a043f6664ca74a3dc9a3cf56edadad6eb3b70d814a5b5f7e1f50952` |
| 解压后 | 单一 FW6598 目录，1,056 个文件 |

将技术 ZIP 解压到新目录。在包含 FW6598 目录的位置运行以下命令，复核文件清单及缓存。请先完成原包还原，仓库精简副本不具备全部原生序列。

~~~text
python FW6598/05_edit/verify_files.py
~~~

## 建议核对顺序

1. 查看 [镜头表](FW6598/shotlist.csv) 和 [按帧检查说明](FW6598/README.md)，对照四块底板落位、主轴入孔、轮圈闭合和座舱试转。四块底板采用 Bullet 刚体烘焙，其余装配件由骨骼、约束和关键帧控制。
2. 打开主工程和独立气流工程。工程不要求在线连接或安装 Sculta。气流缓存已随工程附上，避免对原件释放缓存。
3. 查阅 [刚体参数](FW6598/08_preview/checks/rigid_parameters.csv)、[气流参数](FW6598/08_preview/checks/flow_parameters.csv) 和 [复渲记录](FW6598/08_preview/checks/same_frame.json)。同一台 Windows 电脑跨盘改名、用出厂设置复测，主片和气流各抽首、中、尾三帧，16 位 RGB 像素一致。未使用第二台实体电脑。
4. [工程与素材清单](FW6598/manifest.json)、[创作与权属说明](FW6598/02_assets/rights/创作与权属.md) 和 [第三方素材表](FW6598/02_assets/rights/third_party.csv) 随附。实名签署件与技术文件分开保管。

![固定座舱气流验证的三个时刻](FW6598/08_preview/shots/FLOW_contact.png)
