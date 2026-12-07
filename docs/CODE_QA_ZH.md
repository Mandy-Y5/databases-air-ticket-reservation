# 老师可能问的代码问题与参考回答

更新：2026-11-26，已按老师正式 Part 2 结构和当前服务器端预编译实现重写。先对照源码练习，再用自己的话回答；不把测试通过说成满分保证。

## 优先练熟

购票事务、ticket 与 purchases、联合主键、后端权限、预编译参数、未售票库存和重复代理 ID。

## 1. 整个系统怎么分层？

简短回答：前端用 Jinja 模板、CSS 和少量 JavaScript；Flask 按公共、登录、客户、代理、员工拆成蓝图。共享权限在 auth.py，校验和订票在 services.py，SQL 在 queries.py，数据库连接和事务在 db.py。这样三类用户能复用查询和事务逻辑。

代码定位：app.py:create_app；blueprints/；services.py；queries.py；db.py

英文一句话：The application separates routes, shared services, SQL, and database transactions.

## 2. 一次购票请求是怎么流转的？

简短回答：POST 先验证 CSRF、会话和角色。事务内先锁航班，再核对客户、代理所属航司和剩余容量；优先选尚未出售的 ticket，没有时才分配新票。随后写 purchases；代理订单还写精确邮箱关联，全部一起提交或回滚。

代码定位：services.py:purchase_page；queries.py:lock_flight / available_ticket / insert_purchase

英文一句话：A booking reuses unsold inventory and writes its purchase atomically.

## 3. 为什么航班和飞机需要联合主键？

简短回答：按老师正式结构，飞机用 airline_name 和 airplane_id，航班用 airline_name 和整数 flight_num。编号只在所属航司内部唯一；flight 到 airplane 的联合外键防止使用别的航司飞机。相同数字航班号可以同时存在于不同航司。

代码定位：schema.sql:airplane / flight；queries.py:own_plane

英文一句话：Composite keys preserve identity within each airline.

## 4. ticket 和 purchases 各自存什么？

简短回答：ticket 只有 ticket_id、airline_name、flight_num，指向某一个航班；purchases 才保存购买客户、可空的数字代理 ID 和购买日期。老师规定 purchases 的主键是 ticket_id 与 customer_email 的组合，我保留了这个定义。网页购票通过同一事务防止一张票卖给多个客户。

代码定位：schema.sql:ticket / purchases；services.py:purchase_page

英文一句话：Tickets identify flight inventory; purchases identify the buyer and sale.

## 5. 为什么代理邮箱是键，却还要填 agent ID？

简短回答：正式 booking_agent 以邮箱为主键，数字 booking_agent_id 不是唯一键。登录仍核对邮箱、密码和数字 ID；购买记录保留老师要求的数字 ID，同时在扩展表保存具体代理邮箱，避免同 ID 的两个账号互相看到订单。

代码定位：blueprints/auth_routes.py:login；schema.sql:purchase_agent_identity；purchase_details view

英文一句话：Email identifies the agent while purchases retain the official numeric ID.

## 6. 为什么有 purchase_agent_identity 和 purchase_details？

简短回答：老师的数字代理 ID 不唯一，因此只靠 purchases.booking_agent_id 可能无法区分具体邮箱。新订单用一对一购买关联扩展表明确邮箱；purchase_details 是只读视图，不重复存订单。直接导入的老师数据若 ID 只对应一个账号会自动解析，若对应多个则不猜测、不向任何一个代理暴露，交由可信来源明确关联。

代码定位：schema.sql:purchase_agent_identity / purchase_details；cli.py:link-purchase-agent

英文一句话：The extension disambiguates agent identity without changing the official purchase key.

## 7. 原始学生数据没有购买日期，你怎么处理？

简短回答：老师 purchases 有日期，但我原来的学生数据没有。迁移时保留 NULL，不把航班日期或今天当历史购票日期。页面显示 Unknown，购买日期报表排除这些行；机票、乘客和容量仍保留。这个 NULL 兼容性修改在文档明确列出，新网页订单必须写真实 UTC 日期。

代码定位：migrate_legacy.py:copy_records；queries.py:sales；docs/OFFICIAL_SCHEMA_ALIGNMENT.md

英文一句话：Unknown legacy dates remain NULL; new sales always record the real date.

## 8. 登录和角色验证是怎么做的？

简短回答：按用户选择的角色查询对应账号表，比较密码哈希。代理还要核对 ID。成功后清除旧会话，再写入身份和角色。受保护的请求都会根据会话重新读取数据库用户，之后执行对应角色或权限检查。

代码定位：blueprints/auth_routes.py:login；auth.py:ROLE_QUERY / load_identity / login_required

英文一句话：Authentication establishes identity; authorization checks what that identity may do.

## 9. 密码用的是什么？MD5 安全吗？

简短回答：新注册和演示账号沿用 Part 3 指定的 MD5；用户原始 Part 2 种子用 SHA-256，所以也兼容验证，不改原哈希。两者在这个项目里都不是现代生产级密码方案。真实部署应换成带盐、成本可调的密码哈希；不能说 MD5 本身很安全。

代码定位：auth.py:hash_password / verify_password；blueprints/auth_routes.py:register

英文一句话：MD5 follows the classroom convention; it is not a production password recommendation.

## 10. Flask session 是存在服务器数据库里吗？

简短回答：这个项目用 Flask 默认的签名 cookie 会话，不是数据库会话表。里面保存身份、角色等信息，不保存明文密码。签名用于防篡改，不是加密；浏览器可能读取内容。权限和所属航司仍每次从数据库取。

代码定位：app.py:create_app；config.py；auth.py:load_identity

英文一句话：The session cookie is signed, not encrypted, and permissions are reloaded from the database.

## 11. 退出以后为什么不能继续访问？有没有限制？

简短回答：退出用 POST 且验证 CSRF，调用 session.clear；后续受保护请求没有有效身份，会跳到登录页。这是当前浏览器的退出。项目没有全设备会话撤销表，所以不能声称它实现了跨设备强制注销。

代码定位：blueprints/auth_routes.py:logout；auth.py:login_required

英文一句话：Logout clears the current session; global session revocation is not implemented.

## 12. 为什么隐藏按钮还不够？Admin 和 Operator 怎么分？

简短回答：别人可以绕过界面直接发请求，所以后端装饰器会查角色和最新 permission。Admin 才能建航班、添飞机机场、授权和分配代理；Operator 才能改已有航班状态。两种权限独立，Admin 不自动等于 Operator。

代码定位：auth.py:permission_required；blueprints/staff.py；tests/test_waypoint.py:test_admin_does_not_implicitly_confer_operator

英文一句话：UI visibility helps usability; the backend enforces permissions.

## 13. 怎样防止员工操作别的航司？

简短回答：所属航司从当前数据库员工记录读取，覆盖会话里的旧值。查询和写入都绑定这个航司；不信任表单的 airline 字段。授权前核对目标员工同航司，乘客名单也必须先找到本航司的航班。

代码定位：auth.py:load_identity；services.py:scope；queries.py:own_flight / same_airline_staff

英文一句话：The airline scope comes from the authenticated staff record, never a hidden form field.

## 14. 新注册账号为什么不能立刻管理或代订？

简短回答：注册只插账号，不插 permission 或 booking_agent_work_for。员工要由同航司 Admin 授权；代理要由 Admin 分配航司。实际购票事务再次检查分配，不只靠菜单限制。

代码定位：blueprints/auth_routes.py:register；queries.py:agent_assignment / grant

英文一句话：Registration creates an account without automatically granting authority.

## 15. 怎么防 SQL 注入？有没有真正预编译？

简短回答：固定查询和参数分开传给 db.execute。函数把命名参数改成问号，在服务器执行 PREPARE，然后用驱动绑定的会话变量执行 EXECUTE USING，最后 DEALLOCATE。参数不会拼进查询结构。它是服务器 SQL 级预编译，不是声称 PyMySQL 使用了二进制协议；测试读取服务器 PREPARE 计数确认实际发生。

代码定位：db.py:execute；tests/test_waypoint.py:test_parameterized_queries_are_prepared_on_server_and_preserve_values

英文一句话：Queries use real server-side SQL PREPARE and EXECUTE USING bound values.

## 16. CSRF 和 SQL 注入有什么区别？

简短回答：SQL 注入影响数据库语句结构；CSRF 是诱使已登录浏览器发出不想要的操作。所有 POST 都带与当前会话对应的随机 token，后端比较失败就拒绝；SQL 参数化不能替代 CSRF 防护。

代码定位：auth.py:csrf_token / load_identity；templates/partials/forms.html:csrf

英文一句话：CSRF tokens protect state-changing requests; parameter binding protects SQL inputs.

## 17. 两个人同时抢最后一个座位怎么办？

简短回答：第一次库存读取 FOR UPDATE 锁住航班及关联飞机，让竞争请求依次检查剩余容量。已建但没 purchases 的票不是已售，会在锁内优先复用；没有库存票才新建。两条路径都做过最后一席并发测试，结果只能一个成功，另一个被售罄校验拒绝。

代码定位：services.py:purchase_page；queries.py:lock_flight / count_sold / available_ticket

英文一句话：The flight lock serializes both precreated-ticket and new-ticket sales.

## 18. 为什么要事务？写入一半失败怎么办？

简短回答：ticket 分配、purchases 和代理邮箱注释必须一起成功。transaction() 在异常时 rollback，成功才 commit。若复用一张已存在的未售票而后续失败，票仍存在且未售；不会生成半个订单。AUTO_INCREMENT 回滚后允许有空号，主键不必连续。

代码定位：db.py:transaction；services.py:purchase_page；rollback and concurrency tests

英文一句话：Either the whole purchase commits or all new writes roll back.

## 19. 表单里伪造票价、客户邮箱或代理 ID 会怎样？

简短回答：客户购票的 customer 固定为登录客户；代理身份来自会话，只有它给出的目标客户邮箱是业务输入，且该客户必须存在。票价从航班记录读，佣金由它计算，不接受隐藏输入决定的金额或代理身份。

代码定位：services.py:purchase_page；queries.py:flight / sales；tests/test_waypoint.py:test_customer_purchase_forced_identity_price_and_atomicity

英文一句话：Trusted identity and price are derived by the server, not submitted by the browser.

## 20. 佣金和平均佣金怎么算？怎么避免小数误差？

简短回答：每笔代理订单按票价乘 10%，SQL ROUND 到两位；Python 用 Decimal 求和。平均佣金是该区间佣金总额除以票数，零笔时显示 0，展示时格式化两位。600 美元一张票，本次实际验证得到 60 美元佣金。

代码定位：queries.py:sales / top_customers_commission；services.py:total；blueprints/agent.py:commission

英文一句话：Commission is 10 percent per assisted ticket, aggregated with decimal arithmetic.

## 21. 自选日期为什么内部结束日期多一天？

简短回答：界面 Through date 表示包含当天，因此内部把它变成次日，用 start <= date < end 的半开区间。统一用 UTC；近 30 天是从今天往前 29 天到明天，不是精确到秒的 720 小时。最近六个月图表包含当前月和前五个月，没有订单的月份补 0。

代码定位：services.py:date_range / buckets / today；blueprints/customer.py:spending；blueprints/agent.py:commission

英文一句话：Inclusive dates are translated into half-open UTC intervals.

## 22. 统计是不是按出发日期算？

简短回答：销售、消费和代理佣金按购买日期算。常客和已乘坐历史按已完成的行程筛选；热门目的地按已完成乘客行程的到达日期和城市汇总。老师没有完全定义排名口径，我在文档明确了这一选择，不能把到达日期和购买日期混为一谈。

代码定位：queries.py:sales / frequent / customer_history / destinations；docs/SCHEMA_AND_CONVENTIONS.md

英文一句话：Purchase-date reports and completed-journey reports use different event dates.

## 23. Top 5 和直接/间接收入怎么查？

简短回答：查询先按当前客户、代理或航司限制范围，再 GROUP BY 并按 COUNT 或 SUM 降序 LIMIT 5。收入以 purchases.booking_agent_id 是否为 NULL 区分直接和代理销售；收入是票价毛额，没有扣佣金。佣金固定 10%，金额用 Decimal 汇总。

代码定位：queries.py:top_customers_tickets / top_agents_tickets / revenue

英文一句话：Rankings are scoped aggregates; direct and indirect revenue use the official purchase record.

## 24. 现在价格变了，历史账单会变吗？

简短回答：当前没有修改既有航班票价的网页接口。报表仍连接 flight.price，没有成交价快照；将来若加改价或折扣，必须保存实际成交价，才能避免历史账单变化。此次保留 DECIMAL(10,2) 也是为了不把既有金额的小数截断成老师原始 DECIMAL(10,0)。

代码定位：queries.py:sales / revenue；docs/OFFICIAL_SCHEMA_ALIGNMENT.md

英文一句话：Repricing would require a purchase-price snapshot; existing cents are preserved.

## 25. 异常输入和重复数据怎么处理？

简短回答：服务层校验必填、日期顺序、非负金额、飞机所属关系等；数据库主键和外键再防重复或无效关联。表单能纠正的错误显示在字段附近，越权请求是 403，无法访问的航司航班按 404 返回。数据库写失败由事务回滚。

代码定位：services.py:InputError / validators；blueprints/staff.py；app.py:error handlers

英文一句话：Validation gives useful feedback; database constraints remain the final integrity check.

## 26. 你怎么证明不是只把页面做好看？

简短回答：当前官方结构版本在 MySQL 和 MariaDB 各通过 54 项测试，覆盖角色、异常、并发、预编译、未售票库存、ID 歧义和迁移。我还用浏览器完成客户购票、代理代订与员工建航班改状态，并用 SQL 复核两笔订单和金额；原有两个数据库的数据迁移也逐项比较。

代码定位：tests/test_waypoint.py；docs/TEST_RESULTS.txt；docs/ACCEPTANCE_RESULTS_ZH.md

英文一句话：Role flows, server counters, concurrency checks and row-level migration comparisons provide evidence.

## 27. 哪些事情是你自己做的，哪些用了 AI？

简短回答：据小组贡献表，Mandy 负责架构与核心实现，Terry 负责代码审查、修复和验收测试。小组估计整体贡献分别为 60% 和 40%。Codex 协助实现、数据库适配、测试和文档。

代码定位：reference/Professor_Part2_Official.sql；reference/project2_submission/；docs/CONTRIBUTIONS_1207.md

英文一句话：Mandy led the architecture and implementation. Terry reviewed code, fixed bugs and tested workflows. Codex assisted with development, testing and documentation.

## 28. 如果老师现在让你改一项功能，你从哪里改？

简短回答：先定位对应蓝图和 Q 查询常量，明确用户权限及数据口径；涉及共享购票逻辑就改 services.py；涉及表结构则写清兼容和迁移，不能直接删数据。然后补能验证行为的测试，重跑受影响流程，更新 USE_CASES 和文件清单。

代码定位：blueprints/；queries.py；services.py；tests/；USE_CASES.md

英文一句话：Locate the route, query, and shared service, then verify the resulting behavior.

## 29. 以前的 MU101 怎么变成整数了？

简短回答：老师把 flight_num 定义为 INT。迁移保留真实数字键，旧字母代码按航司分配不冲突的数字，并在 legacy_flight_number 记录对应关系。页面显示数字，旧链接可通过映射继续访问；新建航班只接受正整数，不会把 MU101 隐式转换成 0。

代码定位：migrate_legacy.py:copy_records；services.py:flight_key；schema.sql:legacy_flight_number

英文一句话：Legacy aliases are preserved while the official flight key stays an integer.

## 30. 与老师表结构是否完全一样？

简短回答：十一张核心表的列名、主键和外键关系已经按正式答案核对。为保留现有数据和支持项目，明确保留 UTF8、较宽密码、字符串电话、小数票价、未知历史日期和自增票号，并有两个映射扩展表。不能声称字节级相同；原版 SQL 和每处差异都在文档中供老师检查。

代码定位：reference/Professor_Part2_Official.sql；schema.sql；docs/OFFICIAL_SCHEMA_ALIGNMENT.md

英文一句话：Core relationships match; small compatibility changes are explicitly documented.

## 不要误说

- 签名会话不是加密或全设备注销。
- 当前是服务器 SQL 级 PREPARE，不是 PyMySQL 二进制协议。
- MD5 是课程兼容约定，不是现代生产级密码方案。
- 未出售的 ticket 不等于已售机票；容量依 purchases 判断。
- 原始未知日期不伪造；小数金额不悄悄取整。
- 测试和自查不能保证老师隐藏测试或最终分数。

