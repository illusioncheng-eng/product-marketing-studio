# Product Marketing Studio · 商品营销创作中心

把一款还没有商品编号的样品，从选品、内部试算、预热，带到正式售卖与后续推广。用一条自然语言需求启动，也可以单独使用离线海报排版页或定价计算器。

**中文工作流**　·　**Agent Skills**　·　**Python 3.9+ 标准库**　·　**MIT**

> 给新到的 360 mL 翻盖随行杯做新品预热。目标是每天带包通勤的人。产品还没上架，先写三条朋友圈，再做一张不带价格和购买码的场景海报。

[下载完整项目 ZIP](https://github.com/illusioncheng-eng/product-marketing-studio/archive/refs/heads/main.zip)　·　[查看技能说明](skills/product-marketing-studio/SKILL.md)　·　[查看离线排版页源码](skills/product-marketing-studio/assets/poster.html)

### 三步生成导入包

1. 在电脑下载上面的项目 ZIP 并解压，打开项目文件夹里的 `package.html`。
2. 点击「选择项目文件夹」，选择刚解压出来、同时含有 `package.html`、`LICENSE` 和 `skills` 的这一层。页面只在本机读取 6 个指定文件，不联网。
3. 点击「通用技能包」保存 `product-marketing-studio.zip`，把这个新文件导入支持技能的应用。豆包用户可改选个人或企业插件工程。**请勿把整份 GitHub 项目 ZIP 直接导入。**

仅需排版时，直接打开解压目录中的 `skills/product-marketing-studio/assets/poster.html`。仅需对话时，可以复制 [工作指南](skills/product-marketing-studio/references/playbook.md) 或在打包页保存「对话提示词」。

## 从哪里开始

| 想做的事 | 使用入口 |
| --- | --- |
| 让助手接手整个流程 | 将 [技能目录](skills/product-marketing-studio) 安装到支持 [Agent Skills](https://agentskills.io/specification) 的应用。支持显式选择的客户端可用 `$product-marketing-studio`，其他客户端在技能列表选择 |
| 只做海报 | 下载 [poster.html](skills/product-marketing-studio/assets/poster.html) 原文件，用浏览器打开。选择自有场景图，输入标题、规格或售价，按需加原始标识和商品码，保存 1080 × 1440 PNG |
| 只做内部试算 | 运行 [定价与档案工具](skills/product-marketing-studio/scripts/launch.py)，或将下方示例交给支持计算的助手 |
| 已经有老稿 | 保留获准使用的无字底图和原版本，复核当日渠道、规格和价格，换一段故事 |
| 应用只有聊天输入框 | 使用 [工作指南](skills/product-marketing-studio/references/playbook.md) 作为提示词，按需提供同款资料。不会自动读取其他设备或应用的素材 |

这里的例子均为虚构样品。没有绑定商家账号、商品库或第三方模型。生成新图片、浏览网页、访问销售系统及跨会话保存，取决于当前助手的工具与授权。排版页可以离线使用，需要你自己提供场景图。

## 一件商品，分阶段做

| 阶段 | 一句话委托 | 产出 |
| --- | --- | --- |
| 筹备 | 把供货资料里能证实的特点提炼成三个消费者品名，算两个候选价 | 卖点依据、可比样本、内部试算 |
| 预热 | 同一款杯子分别写清晨地铁站和周末公园两个版本 | 两个角度，无价格、购买码或库存承诺 |
| 上架 | 复用上次的原场景，按已核实的渠道资料做销售版 | 清晰的品名、对应规格、已核售价及可选原码 |
| 复推 | 改成周末送礼的话题，别照抄旧短句 | 新标题与配文，过期活动和旧价格不自动沿用 |
| 暂停 | 这款售罄了，暂时只保留选购指南 | 保留历史，停止购买引导 |

### 可复现的试算

在仓库根目录执行。数字为演示输入。每件进货 85 元，其他已知单位支出 5 元，随成交额收取的费用为 5%，目标贡献率为 20%。

```sh
echo '{"cost":85,"fixed":5,"fee_pct":5,"target_pct":20,"candidates":[109,129],"peers":[119,129,132.5]}' | python3 skills/product-marketing-studio/scripts/launch.py price
```

保本价为 94.74 元，目标贡献率对应的最低售价为 120.00 元。109 元和 129 元两个候选价的单件贡献分别为 13.55 元和 32.55 元。试算不会自动写入销售稿。公式、缺失费用、同规格比较和档案操作见 [计算与档案说明](skills/product-marketing-studio/references/commands.md)。

## 打包与安装

[离线打包页](package.html) 适合支持文件夹选择的桌面浏览器。如果浏览器提示“上传文件夹”，请只选择刚解压的公开项目目录。页面仅使用本地文件，无需登录或提供任何业务资料。

开发者也可以在仓库根目录执行 `python3 tools/package.py`。输出在本地 `dist/`，附有这次构建的 `SHA256SUMS.txt`。两种打包方式的文件内容一致，浏览器生成未压缩的 ZIP，Python 使用压缩格式，所以 ZIP 的体积和校验值会不同。

| 应用 | 本地生成的文件 | 使用方式 |
| --- | --- | --- |
| [WorkBuddy](https://www.codebuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Skills-Market) | `product-marketing-studio.zip` | 技能 → 添加技能 → 上传技能。客户端要求根目录有 SKILL.md 时选 `-flat.zip` |
| [Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude) | `product-marketing-studio.zip` | 在允许上传自定义技能的账号中上传包含技能文件夹的 ZIP |
| [ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) | `product-marketing-studio.zip` | 仅在已提供技能上传功能、管理员允许的工作区中使用 |
| [豆包开放平台](https://open.doubao.com/document/plugin-docs-center/build/prepare-dev-env-dbx-cli) | `-doubao-personal.zip` 或 `-doubao-enterprise.zip` | 选择对应工程，解压后按开放平台流程配置。个人自用和企业专属分别维护。请通过开发工具配置插件工程 |
| 仅支持文本的助手 | `product-marketing-studio-prompt.txt` | 复制到会话或自定义指令，手动提供已获准使用的资料 |
| 离线浏览器 | `poster.html` | 直接本地打开，页面没有外部依赖或网络请求 |

不同平台的版本、组织权限与运行环境各有差异。包结构测试不代表已通过平台审核。支持技能并不自动授予读取本机文件、联网或出图权限。

## 数据与校验范围

- 代码和技能均不需要 API 密钥。档案默认保存在用户私有目录，工作记录使用独立编号和不可覆盖的修订文件。定价命令只向标准输出返回结果。注意宿主对话、命令历史与终端日志的留存方式。
- 不要把真实资料、品牌资产、购买码、报价、密钥或客户信息提交到公开仓库。应用侧使用的内容由使用者核实授权。第三方 AI 的上传、留存和共享规则由该应用决定。
- 检查器拦截常见的未上架销售话术、过期记录、跨款编号和原码错配，不能覆盖所有自然语言形式。核验来源、实物、在售与真实扫码结果仍需要有权限的人员或工具。
- 海报页以浏览器画布渲染。建议按原始比例准备高清图，检查裁切、字形和生成标识。二维码从原件等尺寸放置，码区像素一致不能证明商品落地页正确。

## 验证和贡献

```sh
python3 -B -m unittest discover -s tests -v
node tests/test_poster.mjs
node tests/test_package.mjs
python3 tools/package.py
```

Python 测试覆盖试算、阶段流转、同款绑定、档案隔离、打包及重复构建。可选的 Node.js 18+ 测试验证海报表单与导出逻辑，逐项比对两种打包方式的输出，并检查无关文件是否被排除。海报的最终效果仍需在浏览器里查看。贡献示例请使用虚构数据。许可证见 [MIT](LICENSE)。
