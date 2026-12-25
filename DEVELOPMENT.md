# 源码与验证范围

[build.py](build.py) 生成调查员、双面卡、组牌限制和冒险卡。[build_badge.py](build_badge.py) 生成四种展示徽章。[option.c](option.c) 读取牌组顶层的 option_selected，四个选项对应 004 至 007。选项固定在战役中，冒险卡 003 入场时根据实际专属添加一枚本局标记。

[发布清单](manifest.json) 和 [界面文字](text.json) 来自正式包，可与脚本对照。清单中的图片和编译产物路径仅作引用。完整构建还需要私人美术素材、原版 SDK、游戏数据库、Zig 和本地测试环境。仓库不包含这些文件、游戏存档或编译好的安装包。

## 可以独立复核的内容

使用 Python 3.11 或更新版本，在仓库根目录运行下列命令即可检查冒险参考卡的符号识别。测试使用合成卡文，无需游戏资源。

```powershell
python -B -m unittest discover -s visual-tests -p test_reference_index.py
```

## 正式版的本地验证

- [工坊测试](test-decks.cjs) 检查 041 单入口、30 张限制、专属四选一和必带冒险卡。
- [战役测试](test_signature.py) 包含单人、双人互换座次、幕间升级、尝试改选和读档。
- [队友揭示](test_reference_team.py) 检查《聚集于此》《课外活动》《死亡门前》的补抽与原有符号结算。
- [桃色交易](test_deal.py) 检查全场共享上限、原生忽略毁灭效果和神话阶段推进。
- [污染边界](visual-tests/test_redlines.py) 核对混乱标记的实体身份、原面、迷恋标记和展示徽章的去向。

这些测试在本地核心中执行，包含预置局面。真人联机、所有剧本以及实际界面显示仍需要玩家反馈。
