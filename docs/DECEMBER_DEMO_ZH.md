# 12 月现场验收操作卡

**演示时间为 10–15 分钟，包含额外功能说明。** 12 月 8 日和 10 日安排验收。先在[老师的报名表](https://docs.google.com/spreadsheets/d/1pHY-kYlamFNCpWhmyXmXStrBqiV_5XtQH8qq2Lp0K0E/edit?usp=sharing)确认本组时段。按老师通知，将全组代码提交到 Brightspace 的 `part3_project`，须在本组演示开始前完成，最晚 12 月 10 日。若选 12 月 8 日，应在 8 日演示前提交。

## 上场前

按 README 的 Local setup 在独立空库执行 init-db、seed-demo 和 check-db。现场电脑提前装好依赖并启动 MySQL 和网站。种子数据的日期以初始化当天为准，下面的流程自己创建未来航班，可以在任一演示日使用。每次完整排练换一组未用过的机场、飞机和航班编号。

| 身份 | 登录名 | 用途 |
|---|---|---|
| Customer | clara@example.com | 超售与候补 |
| Customer | alice@example.com | 自购第一张票 |
| Customer | bob@example.com | 接收并核对代理代购的第二张票 |
| Booking agent | agent@example.com | 登录还需输入 ID 1001，可代理 China Eastern |
| Airline staff · Admin + Operator | admin@ce.example | 新增机场、飞机和航班 |
| Airline staff · 普通员工 | staff@ce.example | 验证新增机场受限 |

上述六个演示账号密码均为 `password123`。不同身份切换时先退出，或给客户和代理各用一个独立浏览器会话。

## 12 分钟演示顺序

| 时间 | 现场操作 | 给老师看什么 |
|---|---|---|
| 0–2 分钟 | 注册新的 Customer，使用虚构资料和有效期在未来的护照。登录，进入 My flights，登出。在同一浏览器重新打开 /customer/flights。 | 新账号可登录，登出后需重新登录。 |
| 2–3 分钟 | 以普通 Staff 登录，直接访问 /staff/airports。退出后改用 Admin 登录，打开 Airports，添加 DME / Moscow。 | 普通员工看到 403，管理员能在机场目录中看到新记录。 |
| 3–5 分钟 | 在 Airplanes 新建编号 88、座位数 2 的飞机。用它创建 China Eastern 航班 901，PVG → DME，票价 600、状态 Upcoming。选演示日后两天的 09:00 UTC 起飞，当天 17:00 UTC 抵达。 | 新机场和飞机都能被选中，新航班出现在未来 30 天列表。 |
| 代理登录 | 以 agent@example.com（ID 1001）登录，打开 Overview。统计卡片下方的 Authorized Airlines 在初始演示库中只列出 China Eastern。管理员新增授权后刷新此页即可看到变化。未授权的代理会看到申请授权的提示。 | The dashboard lists the airlines that have authorized this agent. We load the list from booking_agent_work_for and check authorization again at checkout. |
| 5–8 分钟 | Alice 买 901。趁还有一席，再买同一班，应提示 “You already have a ticket for this flight.” 用独立隐私窗口登录代理 agent@example.com（ID 1001），替 Alice 重试，应提示 “Your customer already has a ticket for this flight.” | 仍剩一席。 |
| 8–10 分钟 | 普通窗口退出 Alice，登录 clara@example.com（password123），打开 901 确认页，先不提交。隐私窗口代理替 bob@example.com 买最后一席，佣金增加 60 美元。回到 Clara 的旧页提交，应显示 sold out。名单只有 Alice 和 Bob。 | 第三位乘客无法超售。 |
| 10–12 分钟 | 管理员查看 901 的乘客名单，打开 Revenue comparison。记录 Alice 的直购和 Bob 的代理购票两条路径。 | 名单恰好两人。报表的直购和代理收入各增加 600 美元，代理本单佣金为 60 美元。可在购票前记录基准金额以便比较。 |

## 四个加分功能怎样接进同一场演示

1. **排班冲突**。建好 901 后，尝试给同一架 88 号飞机创建时间重叠的 902，屏幕会指出冲突航班。改为第二天同一时段、同样的 PVG → DME、票价 650，再保存。飞机上一班抵达时也允许开始下一班。
2. **替代航班**。901 售罄后，在搜索结果点 Find alternatives。902 的出发时间、余票和价差 +50.00 会一起显示，可以直接进入其购票页。时间窗从原航班出发时刻起算 72 小时，只显示仍可购买的同机场对航班。
3. **候补排位**。用 Clara 选择 Flight waitlist → Join waitlist，再从 Overview 的 My waitlists 查看排位。重复加入保留原位，退出后下一位自然递进。候补登记不出票，系统没有自动付款或通知流程。
4. **状态履历**。用 admin@ce.example（同时有 Operator 权限）将 901 从 Upcoming 改为 Delayed，再打开该航班的乘客名单。页下同时显示候补人数及变更前后状态、操作人和 UTC 时间。重复保存相同状态不会增加记录。可打开 schema.sql 的 record_flight_status 解释数据库触发器。

在 12 分钟流程中，提前在独立排练库准备一班同路线备选，现场重点做排班冲突和售罄后的选择。其余功能按剩余时间展开。

## 额外功能和代码审查

- **可视化**：在 Revenue comparison 的环形图上指向两类收入，再与下方同一期间的数字核对。正常使用 Chart.js CDN；网络不可用时使用提交包中的同版本副本。
- **防止重复出售最后一席**：展示刚才仍打开的旧确认页，再打开 services.py 的 purchase_page、queries.py 的 lock_flight 和 tests/test_waypoint.py 的 test_concurrent_last_seat。解释为何两个同时到达的请求最多卖出剩下的一席。
- **请求保护**：auth.py 中的权限检查与 CSRF 校验保护写操作；用普通员工和管理员访问同一机场管理页演示差异。区分课程必做的访问控制与实现中的额外保护。老师按实际展示决定加分。
- **现场追问**：按老师指定的用例操作。可演示已起飞航班无法购买、未获航司授权的代理无法代购，以及售罄后乘客名单没有增加。准备打开 schema.sql、USE_CASES.md 和 tests/test_waypoint.py 对照解释。
- **可执行性与署名**：提交前从最终 ZIP 解压，在独立数据库按 README 启动。保留第三方许可证及贡献表中的 AI 协助说明，分工见 CONTRIBUTIONS_1207.md。据小组贡献表，Mandy 负责架构与核心实现，Terry 负责代码审查、修复和验收测试。小组估计整体贡献分别为 60% 和 40%。现场基础分 80，每个问题扣 1–2 分；额外功能由老师评定，之后还会检查代码、可执行性及相似度。

## 三个新功能的课堂演示

新演示库初始化并执行 seed-demo 后，运行 `python -m flask --app app seed-planner-demo`。记下命令输出的周五。这个可选命令应在演示前的当周运行一次。航班日期随初始化生成。

| 页面 | 现场怎么做 | 预期结果 |
|---|---|---|
| Weekend roulette | 从首页进入，填 PVG、命令显示的周五、周日 22:00 UTC、预算 800 美元。点 Reveal trip。 | 示例往返 9701/9702 共 750 美元；同时检查两程座位。目的地揭晓后，客户可分别购买两程。 |
| Connection impact | 普通员工或管理员，在 9703 的乘客名单点 Preview connection impact，先填 0，再填 90 分钟。 | 一名旅客的同机场转机时间由 110 分钟降至 20 分钟。按本演示的 60 分钟阈值，受影响人数从 0 变为 1。 |
| Aircraft capacity preview | 管理员在同页点 Compare aircraft capacity，把当前的 98 号飞机换成 99 号试算。 | 1 名候补可以容纳，剩余 0。返回名单，原分配、售票和候补人数没有变化。 |

建议现场选一次完整搜索和一次延误预览。时间紧时把换机试算保留给老师追问。

### 注册检查演示（约 45 秒）

使用虚构资料和未注册邮箱。密码先填 abcdefgh，再改成 Demo2026。护照号先试 A1，再填 DEMO123456。到期日选昨天应被拒绝，改为 2030-12-31。签发地选 China。电话先试 123，再填 13812345678。地址填 567 / Yangsi Road / Shanghai / Shanghai，选择默认离线检查。把省州改成 California 可演示不匹配。后端退回表单后重新输入密码。每次只演示一项错误，最后再成功提交。

英文讲解：We validate new registrations on the server. We check phone numbering rules, passport format and expiry, and city–region pairs. Street lookup is optional and requires consent. Manual confirmation does not prove the address exists.

### 账号安全演示（建议只选一项现场展示）

先按 README 启用本地模拟邮箱并私下保存演示口令。只用刚注册的练习客户，不修改 Alice、Bob、代理或管理员。每次排练换一个邮箱及护照号。

1. 两次密码故意填不同，点击 Show / Hide，改成一致后完成注册。
2. 换一个邮箱，重复相同签发地和护照号，提交应失败。
3. 可选：同一练习账号连续输错五次。正确密码也会暂时被拒绝。等待五分钟或完成重置。
4. Sign in → Forgot password? → 选择身份并填邮箱（员工填用户名）→ Send reset link → Open local demo inbox。私下输入演示口令，选对收件人，点 Reset password。两次填写不同于旧密码的新密码。
5. 验证旧密码失败、新密码成功。若另一浏览器之前已登录同一账号，刷新受保护页面应要求重新登录。旧链接不能再次提交。

英文：We simulate email delivery locally. The newest link expires after fifteen minutes and can only be used once. Changing the password invalidates existing sessions. The database also prevents duplicate passports from the same issuing country.

## 购票边界 / Booking checks

Alice 买 901。趁还有一席，再买同一班，应提示 “You already have a ticket for this flight.” 用独立隐私窗口登录代理 agent@example.com（ID 1001），替 Alice 重试，应提示 “Your customer already has a ticket for this flight.”

普通窗口退出 Alice，登录 clara@example.com（password123），打开 901 确认页，先不提交。隐私窗口代理替 bob@example.com 买最后一席，佣金增加 60 美元。回到 Clara 的旧页提交，应显示 sold out。名单只有 Alice 和 Bob。

管理员另选空闲飞机创建 903，PVG → LHR，与 901 同日 10:00–16:00 UTC，620 美元。Alice 已买 901 后尝试买 903。弹窗列出 901 和时间。Go back 不出票。要实演 Book anyway，请在收入展示后操作，成功后两张票都保留。

We block duplicate tickets for the same passenger across both booking channels. A different flight with overlapping times triggers a warning. We check availability again before issuing the ticket.

已取消航班不参与时间比较。首尾相接不提醒，不检查最短转机时间。代理只看获授权航司的冲突详情。

## 航班分类与状态历史 / Flight categories

Customer 和 Agent 打开 My flights，Staff 打开 Flight operations。三种身份都可以切换 Upcoming、In progress、Past flights、Cancelled 和 All。客户看自己的票，代理看自己经手的票，员工看本航司。员工默认只看未来 30 天，其他分类可单独按日期筛选。

用 Operator 打开 All，选一班独立练习航班，记下原状态。改为 Cancelled 后检查它只在 Cancelled 和 All 中出现，再恢复原状态。不要取消用于候补和收入演示的 901。演示自动更新时，可用空闲飞机新建一班两分钟后起飞、再过两分钟抵达的短时测试航班。分别在计划起飞和抵达后刷新，查看 In progress、Past flights 和乘客名单下方的 Status history。若中途未访问，系统直接补到当前状态。

按 UTC 计划时间模拟。打开或刷新业务页面时，Upcoming 和 Delayed 在计划起飞时转为 In progress，到达时转为 Arrived。系统没有实时航班数据，延误标签不会自动推迟时间。已取消航班保持取消。历史中的 Automatic (UTC) 表示系统更新，时间是实际写入时间。In progress 为空也可能完全正常。

All three roles use the same flight categories. On refresh, the demo advances flights using scheduled UTC times. Cancelled flights stay cancelled. The history distinguishes automatic changes from operator updates.
