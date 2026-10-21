# 老师可能问的代码问题与参考回答

这些回答按当前真实实现编写。先对照源码讲一遍，再用自己的话回答；没有实现的能力不要声称已经具备。每题可先说“简短回答”，老师追问再打开定位文件。

## 最先练熟的五题

购票请求流程、联合主键和外键、后端权限、最后一席并发与事务、统计日期。它们最能反映你是否理解数据库项目。

## 1. 整个系统怎么分层？

简短回答：前端用 Jinja 模板、CSS 和少量 JavaScript；Flask 按公共、登录、客户、代理、员工拆成蓝图。共享权限在 auth.py，校验和订票在 services.py，SQL 在 queries.py，数据库连接和事务在 db.py。这样三类用户能复用查询和事务逻辑。

代码定位：app.py:create_app；blueprints/；services.py；queries.py；db.py

英文一句话：The application separates routes, shared services, SQL, and database transactions.

## 2. 一次购票请求是怎么流转的？

简短回答：用户提交 POST，先验证 CSRF、会话和角色，再在事务中锁定航班，检查出发时间、状态、客户、代理分配和剩余座位。最后同时写 ticket 和 ticket_purchase，成功提交后重定向到机票列表。

代码定位：auth.py:load_identity/login_required；services.py:purchase_page；db.py:transaction

英文一句话：A booking is validated and written atomically inside one transaction.

## 3. 为什么航班和飞机需要联合主键？

简短回答：飞机编号只在所属航司内部唯一，所以飞机用 airline_name 和 id；航班也用 airline_name 和 flight_num。flight 到 airplane 的联合外键保证这个航班使用本航司机队里的飞机，不能只用一个可能重复的飞机编号。

代码定位：schema.sql:airplane / flight；queries.py:own_plane

英文一句话：Composite keys preserve identity within each airline.

## 4. ticket 的外键分别表达什么关系？

简短回答：联合外键关联航班，customer_email 指向购买者，booking_agent_email 指向可选的协助代理。customer_email 不允许 NULL；直接购票时代理为 NULL，代理购票时保存真实登录代理的邮箱。

代码定位：schema.sql:ticket；queries.py:insert_ticket

英文一句话：The ticket records its flight, customer, and optional assisting agent.

## 5. 为什么代理邮箱是键，却还要填 agent ID？

简短回答：这是按已有 Part 2 结构实现：邮箱是主键，数字 ID 是额外登录凭据。数字 ID 没有 UNIQUE，因此授权和订单隔离用邮箱；不把一个可能重复的数字当成唯一身份。登录时仍核对邮箱、密码和 ID。

代码定位：auth_routes.py:login（实际文件 blueprints/auth_routes.py）；queries.py:agent_user / tickets / agent_assignment

英文一句话：Email is the agent identity; the numeric ID is an additional credential.

## 6. 为什么新增 ticket_purchase？

简短回答：原始十张表没有购买日期，但 Part 3 要统计月销售、消费和近 30 天佣金，必须有购买日期。扩展表以 ticket_id 为主键和外键，只补日期，不改变原 ticket 的关系；两张表在同一事务写入。

代码定位：schema.sql:ticket_purchase；queries.py:insert_purchase；services.py:purchase_page

英文一句话：The extension stores purchase dates needed by Part 3 reports.

## 7. 原始数据没有购买日期，你怎么处理？

简短回答：不把出发日期当购买日期，也不随便填今天。原始导入的日期扩展行是 NULL，页面显示 Unknown；按购买日期的报表排除这些记录，但机票列表、乘客名单和容量仍保留它们。新订单才记录真实 UTC 日期。

代码定位：project2_import.py:import_project2；queries.py:sales / tickets

英文一句话：Unknown historical purchase dates remain NULL instead of being invented.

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

简短回答：别人可以绕过界面直接发请求，所以后端装饰器会查角色和最新 staff_permission。Admin 才能建航班、添飞机机场、授权和分配代理；Operator 才能改已有航班状态。两种权限独立，Admin 不自动等于 Operator。

代码定位：auth.py:permission_required；blueprints/staff.py；tests/test_waypoint.py:test_admin_does_not_implicitly_confer_operator

英文一句话：UI visibility helps usability; the backend enforces permissions.

## 13. 怎样防止员工操作别的航司？

简短回答：所属航司从当前数据库员工记录读取，覆盖会话里的旧值。查询和写入都绑定这个航司；不信任表单的 airline 字段。授权前核对目标员工同航司，乘客名单也必须先找到本航司的航班。

代码定位：auth.py:load_identity；services.py:scope；queries.py:own_flight / same_airline_staff

英文一句话：The airline scope comes from the authenticated staff record, never a hidden form field.

## 14. 新注册账号为什么不能立刻管理或代订？

简短回答：注册只插账号，不插 staff_permission 或 agent_works_for。员工需要同航司 Admin 授权；代理需要 Admin 分配航司。购票时再次检查代理分配，不能只在导航菜单上限制。

代码定位：blueprints/auth_routes.py:register；queries.py:register_staff / register_agent / agent_assignment

英文一句话：Registration creates an account without automatically granting authority.

## 15. 怎么防 SQL 注入？这是 MySQL 服务器端预编译吗？

简短回答：应用把固定 SQL 和参数分开，统一 cursor.execute(sql, params)，不把用户文本拼进 SQL。PyMySQL 处理参数转义和绑定；不能把它描述成 MySQL 二进制协议的服务器端 PREPARE。若老师特指服务器端预编译，需要确认要求并使用支持该模式的驱动，当前实现没有声称启用该协议。

代码定位：db.py:execute；queries.py；tests/test_waypoint.py:test_parameter_binding_and_escaped_output

英文一句话：SQL text and values are passed separately; PyMySQL parameterization is not server-side PREPARE.

## 16. CSRF 和 SQL 注入有什么区别？

简短回答：SQL 注入影响数据库语句结构；CSRF 是诱使已登录浏览器发出不想要的操作。所有 POST 都带与当前会话对应的随机 token，后端比较失败就拒绝；SQL 参数化不能替代 CSRF 防护。

代码定位：auth.py:csrf_token / load_identity；templates/partials/forms.html:csrf

英文一句话：CSRF tokens protect state-changing requests; parameter binding protects SQL inputs.

## 17. 两个人同时抢最后一个座位怎么办？

简短回答：订票事务的第一次数据库读取是 FOR UPDATE，锁住选定航班及关联飞机行。第二个购买请求等待；第一个提交后，第二个再检查已售数量，满座就拒绝。所有应用购票入口都走这条路径，不能只依赖页面上显示的余票。

代码定位：queries.py:lock_flight / count_sold；services.py:purchase_page；tests/test_waypoint.py:test_concurrent_last_seat

英文一句话：The locking read serializes competing bookings before the inventory check.

## 18. 为什么要事务？第二次写入失败怎么办？

简短回答：ticket 和日期记录必须一起存在。transaction() 显式 begin，全部成功才 commit，任何异常 rollback。自动化测试模拟日期写入失败，确认没有多出来的 ticket 或孤立记录。回滚后的 AUTO_INCREMENT 有空号是正常现象，不应要求编号连续。

代码定位：db.py:transaction；services.py:purchase_page；tests/test_waypoint.py:test_write_failure_rolls_back_ticket_and_purchase

英文一句话：Either both records commit or both roll back; ticket IDs need not be gap-free.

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

简短回答：Top 5 先按当前代理或航司过滤，再按客户/代理 GROUP BY，COUNT 或 SUM 后降序排序，LIMIT 5。直接收入是 ticket.booking_agent_email 为 NULL 的票价总和；非 NULL 为代理销售。这里比较的是航空公司毛收入，没有先扣代理佣金。

代码定位：queries.py:top_customers_tickets / top_agents_tickets / revenue

英文一句话：Rankings use scoped aggregation; the revenue comparison reports gross fares.

## 24. 现在价格变了，历史账单会变吗？

简短回答：当前版本没有修改既有航班票价的网页接口，报表连接 flight.price，按固定票价前提工作。它没有独立保存成交价快照；如果以后加改价或折扣，必须在购买时保存实际成交价和佣金，否则历史金额可能变化。

代码定位：queries.py:sales / revenue；schema.sql:ticket；blueprints/staff.py:create_flight

英文一句话：Historical prices are not snapshotted; adding repricing would require a schema extension.

## 25. 异常输入和重复数据怎么处理？

简短回答：服务层校验必填、日期顺序、非负金额、飞机所属关系等；数据库主键和外键再防重复或无效关联。表单能纠正的错误显示在字段附近，越权请求是 403，无法访问的航司航班按 404 返回。数据库写失败由事务回滚。

代码定位：services.py:InputError / validators；blueprints/staff.py；app.py:error handlers

英文一句话：Validation gives useful feedback; database constraints remain the final integrity check.

## 26. 你怎么证明不是只把页面做好看？

简短回答：有真实 MySQL/MariaDB 数据和 39 项自动化测试，还做了三角色的浏览器联动验收。新增三张票后，机票归属、已售座位、购买日期和收入增量均用 SQL 对过；权限不足、跨航司和售罄请求也被实际拒绝。图表的数据由数据库查询产生。

代码定位：tests/test_waypoint.py；docs/ACCEPTANCE_RESULTS_ZH.md；docs/TEST_RESULTS.txt

英文一句话：Browser flows, negative tests, concurrency tests, and SQL totals provide complementary evidence.

## 27. 哪些事情是你自己做的，哪些用了 AI？

简短回答：按实际情况回答：我的 Project 2 表结构和数据是我已有的满分作业；这个 Web 项目的实现、测试和文档有 Codex 协助。我会打开代码解释核心查询、权限和事务，不把 AI 生成的部分说成完全独立手写。应遵守老师的具体 AI 使用规定。

代码定位：reference/project2_submission/；docs/CONTRIBUTIONS.md

英文一句话：My prior Project 2 work is the schema baseline; the web implementation was prepared with AI assistance.

## 28. 如果老师现在让你改一项功能，你从哪里改？

简短回答：先定位对应蓝图和 Q 查询常量，明确用户权限及数据口径；涉及共享购票逻辑就改 services.py；涉及表结构则写清兼容和迁移，不能直接删数据。然后补能验证行为的测试，重跑受影响流程，更新 USE_CASES 和文件清单。

代码定位：blueprints/；queries.py；services.py；tests/；USE_CASES.md

英文一句话：Locate the route, query, and shared service, then verify the resulting behavior.

## 现场不要误说的六件事

- Flask 签名会话不是加密会话，也不是数据库会话表。
- PyMySQL 参数化不能宣称成 MySQL 服务器端 PREPARE。
- MD5 不能称为现代生产级安全密码方案。
- NULL 购买日期不是 0，也不是航班出发日期。
- 通过 39 项测试不是保证所有隐藏测试或保证满分。
- 没有实现真实支付、退改签、改价快照或全设备强制注销；这些不是本次 PDF 的必需功能。

