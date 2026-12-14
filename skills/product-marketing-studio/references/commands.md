# 本地档案和计算器

这些命令由有权限的助手执行，路径以技能目录为基准。使用 Python 3.9 或更高版本的标准库，断网也可工作。默认档案在用户目录的 `.product-marketing-studio/records`，可在子命令前加 `--library` 指向独立私有目录。不将业务记录写入开源仓库。所有命令只在本地运行，不读取销售后台，也不会自动发布。

## 一个完整例子

以下是虚构的样品。示例中的名称、金额和编号不能当作真实商品证据。每个档案对应一个商品规格和一个渠道，消费者与员工分档。首次只知道品名也能建档。数据通过标准输入提供，真实敏感数据不要粘贴到公开对话、共享终端历史或临时脚本中。

```sh
echo '{"name":"翻盖随行杯","model":"DEMO-CUP","variant":"360 mL","channel":"消费者"}' | python3 scripts/launch.py start
python3 scripts/launch.py find 翻盖随行杯
```

使用返回的本地编号替换下方的 `pm-000000000000`。相同品名、型号、规格、渠道和本地键再次提交会找到旧档。已确认是不同实物的重名商品可在新建时传 `"separate":true`。每次改变阶段都会保留原版本。

```sh
python3 scripts/launch.py advance pm-000000000000 teaser
echo '{"text":"进站前，先喝一口。360 mL 的翻盖随行杯。"}' | python3 scripts/launch.py check pm-000000000000
python3 scripts/launch.py show pm-000000000000
```

真实上架后使用 `advance 编号 live` 并从标准输入传入下列字段。不能把示例原样用于实际任务。

| 字段 | 内容 |
| --- | --- |
| checked_on | 实际核对的北京时间日期 YYYY-MM-DD |
| product_id、sku | 后台商品号和规格号，使用字符串保留前导零。无独立规格号可省略 sku |
| channel、status | 档案原渠道和“在售”，其他状态改用暂停或预热 |
| source | 简短说明实际看过的渠道及位置，禁填账号、凭据或完整后台链接 |
| price、stock | 核实后的售价和可售数。缺任意一项就省略该项。已知为零请暂停 |
| code_product_id、code_sha256 | 仅在已核实原码对应商品时一起填入。用 `python3 scripts/launch.py hash 同款原码.png` 获取原件摘要 |

复推用 `advance 编号 repeat` 并重新提供当期核实信息。暂停用 `advance 编号 paused`。若商品号或已绑定的规格号改变，另建档案。数字价格不可从试算结果自动写入。检查稿件时，可把 `text`、`prices` 数组、`channel`、`with_code` 布尔值及 `code_hash` 传给 `check`。检测基于常见词和字段，无法识别所有变体或查验真实交易页面。必须结合人工复核。

## 独立试算

```sh
echo '{"cost":85,"fixed":5,"fee_pct":5,"target_pct":20,"candidates":[109,129],"peers":[119,129,132.5]}' | python3 scripts/launch.py price
```

示例每件进货 85 元，其他费用 5 元，平台费率 5%，目标贡献率 20%。保本价 94.74 元，达到目标的最低售价 120.00 元。109 元的单件贡献为 13.55 元，129 元的单件贡献为 32.55 元。前者不达目标。传入的三个同规格可比样本中位数为 129 元。所有数字均为演示。

`fixed` 和 `fee_pct` 缺失时按零试算并返回未填字段，向用户说明局限。百分比输入 5 表示 5%。若只做试算，不需要创建档案。结果输出到当前终端，不自动写入档案或外发。
