# OptiScaler 中文覆盖复查 · 2026-12-16

| 核对项 | 正式版 v0.9.5 | 开发版 master |
| --- | ---: | ---: |
| 上游提交 | `90d9568d576d` | `dc0e2a1fd339` |
| 原主分支有效词条 | 743 | 979 |
| 原主分支已知缺译 | 42 | 346 |
| 新扫描相对原清单：新增 / 不再匹配 | 57 / 2 | 407 / 2 |
| 复查后有效词条 | 798 | 1,384 |
| 本次补齐的有效词条（含旧 PR 已译） | 90 | 704 |
| 复查后缺译 / 过期 | 0 / 0 | 0 / 0 |

上游两条线有共用英文文本，数字不能直接相加。相对主分支 `eded9bcff49b`，保留原 909 条记录，承接草稿 [#1](https://github.com/Night-SHANG/OptiScaler-CN/pull/1) 的 428 条记录和菜单扫描修复，再补入 344 条记录。1,681 条共享记录中，两个版本去重后共使用 1,558 条。本次有效新增 730 条；包括 DXVK 等需保留原样的技术标识。没有把自动译文标为人工审核。

## 修复范围

- 重投影、帧生成、光线重建、低延迟、Vulkan 呈现模式、图形设置、状态页及相机不可用原因，以及 DLSSG 不受支持时的 Windows 弹窗和通知默认标题。
- 标签栏、面板标题、悬浮提示、热键、通知、下拉框已选项与状态值。特别检查“各向异性过滤”未选定时的“自动”，不能只翻译下拉列表里的选项。
- FPS 叠加层使用校验过的中文字体。设置键、剪贴板配置、插件名称和 ImGui 控件标识仍保留原始值。
- 保持英文运行时回退。同步阶段保留待翻译清单；严格构建和发布检查新增缺译及过期拦截。

## 可复核方法

1. `python -m unittest discover -s tests -v`
2. `python tools/check_localization.py --channel all --strict`；`python tools/update_translation_memory.py --check`
3. 分别按 `Localization/{stable,master}/meta.json` 的上游提交准备干净源码，执行 `python tools/localize_source.py --source _upstream --channel stable`，然后执行 `python tools/verify_materialized_ui.py --source _upstream --channel stable`。开发版同样执行，改为 `--channel master`。不要在已插入译文的源码上再次插入。
4. Windows x64 按官方解决方案分别构建，并直接校验 ZIP 的 SHA-256、默认语言、x64 PE 标识和 DLL 中所有有效词条的键与译文。进入游戏后还需用 Insert 菜单检查各选项、悬停提示、切换语言、FPS 叠加层、设置保存与恢复。未实测的第三方插件、外部动态字符串及真机显示不能从扫描百分比推断。

这里的“缺译 0”表示已扫描的有效词条均有匹配译文，不是每款游戏、每张显卡上的所有界面都已经过人工实测。

## 发布后复查

已从 [Windows 构建](https://github.com/Night-SHANG/OptiScaler-CN/actions/runs/49773101168) 下载并核对两个安装包。公开发布页的 ZIP 摘要与校验过的文件一致。

- [正式版 v0.9.5 汉化修订版 2](https://github.com/Night-SHANG/OptiScaler-CN/releases/tag/cn-v0.9.5-90d9568d-r2)：复查 18 个下拉框的预览及同类显示路径，未发现新的漏译。
- [开发预发布 master dc0e2a1f](https://github.com/Night-SHANG/OptiScaler-CN/releases/tag/cn-master-dc0e2a1f-20261216)：复查 21 个下拉框的预览及同类显示路径，发现两处已有译文但未调用：FSR FG 提供程序未选择时显示 Default，低延迟状态遇到未知值时显示 Unknown。维护分支补齐显示调用和回归用例；已发布的两个 ZIP 未被替换。
- 原版安装脚本、产品与技术标识，以及外部插件自带文字不在内置菜单翻译范围内。未进行真实游戏/GPU 菜单测试。
