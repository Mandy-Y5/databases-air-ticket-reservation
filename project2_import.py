"""Import the supplied SQL seed without changing its original rows or dates."""
from pathlib import Path
from db import execute,one,transaction
from migrate_legacy import EMPTY_CHECK


def import_project2():
    path=Path(__file__).parent/'reference'/'project2_submission'/'02_insert_data-2.sql'
    script='\n'.join(line for line in path.read_text().splitlines() if not line.lstrip().startswith('--'))
    with transaction():
        if one(EMPTY_CHECK)['n']:raise ValueError('Target must be initialized and empty. No existing data was changed.')
        for statement in script.split(';'):
            statement=statement.strip()
            if not statement or statement.upper().startswith('USE ') or statement.upper() in ('START TRANSACTION','COMMIT'):continue
            execute(statement)
        # Part 2 never recorded purchase dates. NULL is explicit, not a fabricated date.
        execute('INSERT INTO ticket_purchase(ticket_id,purchase_date) SELECT ticket_id,NULL FROM ticket')
        return {table:one('SELECT COUNT(*) AS n FROM '+table)['n'] for table in
                ('airline','airport','customer','booking_agent','airline_staff','flight','ticket')}
