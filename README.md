# RGB Full CLI · 把视频动捕流程做成 Codex Skill

给 Codex 一段参考视频和指定角色，先判断这台机器能做什么，再安排动捕、Blender 制作与交付检查。面向需要反复处理不同镜头的技术美术与动画团队。

![办公室镜头从双人走位到抽屉特写，白模成片节选预览](assets/demo.gif)

已有项目的目标效果 · Calibrated.mp4 · 451 帧 / 30 fps · 上图为降采样预览。该片早于本版入口脚本，不能作为全自动生成的证明。

[五页作品集](assets/portfolio.pdf) · [Skill 原文（公开版）](SKILL.md) · [Python 入口](scripts/rgb_job.py) · [测试用例](tests/test_job.py)

## 我设计了哪些环节

| 制作中的问题 | Skill 的判断 | 实现与可检查的结果 |
| --- | --- | --- |
| 用户说“沿用上次的白模” | 核对资产、视频来源和动作时间范围，缺少对应关系时先确认 | [输入与分流](SKILL.md#输入与分流)，避免拿错角色或重复计算 |
| 重建前不知道模型是否齐全 | 默认只预检，区分相机缺失和其他缺失 | [命令行封装](scripts/rgb_job.py) 输出阶段和缺失清单，缺模型时阻止重建 |
| 多个任务竞争显存 | 重建使用同一工作区的文件锁，Blender 分阶段运行 | 脚本负责加锁，Skill 负责安排执行顺序 |
| 动捕成功但角色滑步或穿模 | 分别检查镜头、根位移和接触时刻 | [交付门槛](SKILL.md#交付门槛) 记录偏差与插值帧 |

贡献范围为任务分流、工具调用、异常策略与验收规则。动作估计使用已有 RGB MoCap / FlowHMR，三维编辑依赖 Blender。入口脚本到 RGB 工程和轨迹摘要为止，后续由 Codex 按镜头继续操作。本仓库是 Windows 制作流程的公开展示版，已将本机路径改为环境变量，另补了独立测试。

## 一个真实的决策过程

用上方白模成片作为预检输入，保持同一文件、环境和脚本，只改变一个参数。以下是本机实际输出摘要。

~~~text
2580,1080,30/1,15.033333,451
auto                missing: ['Scene Camera / VGGT-Omega 512']
auto --body-only    missing: []
~~~

第二次允许在静态相机假设下继续身体动捕。移动镜头仍需在 Blender 里独立求解机位，否则容易把摄影机横移算成人物走动。若缺的是身体模型，这条分支无效。两次都停在预检，未重建或验证动作精度。

## 如何验证

Windows + Python 3.10 或更高版本，在仓库根目录运行。单元测试模拟外部程序，不需要显卡、模型或客户视频。

~~~powershell
python -m unittest discover -s tests -v
~~~

真实预检需要本地 RGB MoCap 安装，包含 runtime/python.exe、cli_boot.py 和 tools/bin/ffprobe.exe。下面的路径按实际情况修改。将仓库作为工作目录，在 Codex 中指定读取根目录 SKILL.md 即可按流程操作。

~~~powershell
$env:RGB_HOME = 'D:\RGBMoCap'
$video = 'D:\shots\reference.mp4'
& "$env:RGB_HOME/runtime/python.exe" -X utf8 scripts/rgb_job.py auto $video
~~~

有条件地追加 --body-only 重新预检。确认输入、模型和资源后，追加 --execute 才会真正运行。执行会写入 output/jobs/ 下的独立目录。仓库不分发第三方运行时、模型权重、客户原片或角色资产。
