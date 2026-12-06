from pathlib import Path
import click
from db import execute


def execute_script(path, after_marker=None):
    source = path.read_text()
    if after_marker:
        source = source.split(after_marker, 1)[1]
    script='\n'.join(line for line in source.splitlines() if not line.lstrip().startswith('--'))
    for statement in script.split(';'):
        if statement.strip():execute(statement)


def register_cli(app):
    @app.cli.command('enable-demo-inbox')
    def enable_demo_inbox():
        """Generate a private local presenter key. Never commit or share this file."""
        import secrets,os
        root=Path(app.instance_path)
        root.mkdir(parents=True,exist_ok=True)
        path=root/'demo-inbox.key'
        if not path.exists():
            with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'w') as out:
                out.write(secrets.token_urlsafe(15))
        click.echo('Local presenter key: '+path.read_text().strip())

    @app.cli.command('upgrade-accounts')
    def upgrade_accounts():
        """Add passport uniqueness without deleting existing records."""
        if execute("SHOW INDEX FROM customer WHERE Key_name='uq_passport'"):
            click.echo('Passport index already installed.')
            return
        if execute('SELECT 1 AS duplicate FROM customer GROUP BY passport_country,passport_number HAVING COUNT(*)>1 LIMIT 1'):
            raise click.ClickException('Duplicate passport pairs exist. Review them before upgrading. No rows were changed.')
        execute('ALTER TABLE customer ADD UNIQUE KEY uq_passport (passport_country,passport_number)')
        click.echo('Passport index installed.')

    @app.cli.command('init-db')
    def init_db():
        """Create tables in a NEW empty configured database. Never drops tables."""
        execute_script(Path(app.root_path)/'schema.sql')
        click.echo('Official schema initialized. Choose seed-demo or seed-project2 once, or migrate into this empty target.')

    @app.cli.command('upgrade-flight-tools')
    def upgrade_flight_tools():
        """Add waitlists and status history to an existing official database."""
        execute_script(Path(app.root_path)/'schema.sql', after_marker='-- Optional flight operations')
        click.echo('Flight tools ready.')

    @app.cli.command('seed-demo')
    def seed_demo():
        """Populate empty schema with the supplied rolling-date seed.sql."""
        from db import get_db
        try:execute_script(Path(app.root_path)/'seed.sql')
        except Exception:get_db().rollback();raise
        click.echo('Seeded 24 flights / 60 purchases. Demo password: password123.')

    @app.cli.command('seed-planner-demo')
    def seed_planner_demo():
        """Add the optional classroom scenario after seed-demo, once."""
        from pymysql.err import IntegrityError
        from planner_demo import add_planner_demo
        try:
            friday = add_planner_demo()
        except IntegrityError as exc:
            raise click.ClickException('Use the rolling demo dataset. Aircraft 98/99 and flights 9701–9704 must be unused. No scenario rows were added.') from exc
        click.echo(f'Weekend search: PVG, Friday {friday}, USD 800, Sunday 22:00 UTC. Staff previews: flight 9703, aircraft 99.')

    @app.cli.command('seed-project2')
    def seed_project2():
        """Import the user's original Project 2 rows into an initialized EMPTY schema."""
        from project2_import import import_project2
        try:counts=import_project2()
        except ValueError as exc:raise click.ClickException(str(exc)) from exc
        click.echo('Original Project 2 imported: '+str(counts)+'. Purchase dates remain unknown.')

    @app.cli.command('link-purchase-agent')
    @click.option('--ticket-id',required=True,type=int)
    @click.option('--customer',required=True)
    @click.option('--agent-email',required=True)
    def link_purchase_agent(ticket_id,customer,agent_email):
        """Resolve an imported ambiguous numeric agent ID using verified ownership."""
        from db import one,transaction
        with transaction():
            purchase=one('SELECT booking_agent_id FROM purchases WHERE ticket_id=%(ticket)s AND customer_email=%(customer)s FOR UPDATE',{'ticket':ticket_id,'customer':customer})
            agent=one('SELECT booking_agent_id FROM booking_agent WHERE email=%(email)s',{'email':agent_email})
            if not purchase or not agent or purchase['booking_agent_id'] is None or purchase['booking_agent_id']!=agent['booking_agent_id']:
                raise click.ClickException('Purchase and agent must exist and have the same non-NULL numeric ID.')
            execute("INSERT INTO purchase_agent_identity VALUES(%(ticket)s,%(customer)s,%(email)s) ON DUPLICATE KEY UPDATE agent_email=%(email)s",{'ticket':ticket_id,'customer':customer,'email':agent_email})
        click.echo('Explicit purchase-agent identity linked; verify check-db.')

    @app.cli.command('check-db')
    def check_db():
        """Verify official purchase integrity; unsold ticket inventory is valid."""
        from db import one
        try:
            version=one('SELECT VERSION() AS version')['version']
            ambiguous=one('SELECT COUNT(*) AS n FROM purchase_details WHERE booking_agent_id IS NOT NULL AND booking_agent_email IS NULL')['n']
            shared=execute('SELECT ticket_id FROM purchases GROUP BY ticket_id HAVING COUNT(*)>1')
            overbooked=execute("""SELECT f.airline_name,f.flight_num FROM flight f
                JOIN airplane a ON a.airline_name=f.airline_name AND a.airplane_id=f.airplane_id
                JOIN ticket t ON t.airline_name=f.airline_name AND t.flight_num=f.flight_num
                JOIN purchases p ON p.ticket_id=t.ticket_id
                GROUP BY f.airline_name,f.flight_num,a.seats HAVING COUNT(DISTINCT t.ticket_id)>a.seats""")
        except Exception as exc:
            raise click.ClickException('Cannot read the official Waypoint schema. Check DB settings and initialize or migrate a new target using README.') from exc
        tools = one("""SELECT COUNT(*) AS n FROM information_schema.tables
            WHERE table_schema=DATABASE() AND table_name IN ('flight_waitlist','flight_status_history')""")
        if tools['n'] != 2:
            raise click.ClickException('Run upgrade-flight-tools on this official database before starting the updated app.')
        if ambiguous:raise click.ClickException('Imported agent identity is ambiguous or inconsistent. Resolve with link-purchase-agent before serving agent reports.')
        if shared or overbooked:raise click.ClickException('Multiple owners for one ticket or overbooked flights were found.')
        click.echo('Database ready: '+version+'. Purchase identities and sold-seat capacity verified. Unsold tickets are valid.')
