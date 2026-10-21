from pathlib import Path
import click
from db import execute


def execute_script(path):
    script='\n'.join(line for line in path.read_text().splitlines() if not line.lstrip().startswith('--'))
    for statement in script.split(';'):
        if statement.strip():execute(statement)


def register_cli(app):
    @app.cli.command('init-db')
    def init_db():
        """Create tables in a NEW empty configured database. Never drops tables."""
        execute_script(Path(app.root_path)/'schema.sql')
        click.echo('Schema initialized. Run seed-demo once to add fictional data.')

    @app.cli.command('seed-demo')
    def seed_demo():
        """Populate empty schema with the supplied rolling-date seed.sql."""
        from db import get_db
        try:execute_script(Path(app.root_path)/'seed.sql')
        except Exception:get_db().rollback();raise
        click.echo('Seeded 24 flights / 60 purchases. Demo password: password123.')

    @app.cli.command('seed-project2')
    def seed_project2():
        """Import the user's original Project 2 rows into an initialized EMPTY schema."""
        from project2_import import import_project2
        try:counts=import_project2()
        except ValueError as exc:raise click.ClickException(str(exc)) from exc
        click.echo('Original Project 2 imported: '+str(counts)+'. Purchase dates remain unknown.')

    @app.cli.command('check-db')
    def check_db():
        """Verify connectivity and reservation consistency without changing data."""
        from db import one
        try:
            version=one('SELECT VERSION() AS version')['version']
            orphans=one('SELECT COUNT(*) AS n FROM ticket t LEFT JOIN ticket_purchase p ON p.ticket_id=t.ticket_id WHERE p.ticket_id IS NULL')['n']
            overbooked=execute("""SELECT f.airline_name,f.flight_num FROM flight f
                JOIN airplane a ON a.airline_name=f.airline_name AND a.id=f.airplane_id
                JOIN ticket t ON t.airline_name=f.airline_name AND t.flight_num=f.flight_num
                GROUP BY f.airline_name,f.flight_num,a.seats HAVING COUNT(*)>a.seats""")
        except Exception as exc:
            raise click.ClickException('Cannot read the Waypoint schema. Start MySQL, export DB credentials and follow README initialization steps.') from exc
        if orphans or overbooked:raise click.ClickException('Data check failed: orphan tickets or overbooked flights were found.')
        click.echo('Database ready: '+version+'. No orphan tickets or overbooked flights.')
