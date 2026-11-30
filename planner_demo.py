"""Optional fictional inventory for rehearsing the three read-only planners."""
from datetime import datetime, time, timedelta

from db import execute, transaction
from queries import Q
from services import today


def add_planner_demo():
    day = today()
    friday = day + timedelta(days=(4 - day.weekday()) % 7 or 7)
    departure = datetime.combine(friday, time(8))
    airline = 'China Eastern'
    with transaction():
        for plane, seats in [(98, 1), (99, 6)]:
            execute(Q['add_plane'], dict(airline=airline, plane=plane, seats=seats))
        for number, source, dest, offset, duration, plane, price in [
            (9701, 'PVG','JFK',timedelta(0),12,99,350), (9702,'JFK','PVG',timedelta(hours=44),12,99,400),
            (9703, 'PVG','JFK',timedelta(days=3),12,98,350), (9704,'JFK','LAX',timedelta(days=3,hours=13,minutes=50),6,99,120)
        ]:
            start = departure + offset
            execute(Q['create_flight'],dict(airline=airline,number=number,source=source,destination=dest,
                    departure=start,arrival=start+timedelta(hours=duration),plane=plane,price=price,status='Upcoming'))
        for number in (9703,9704):
            key = dict(airline=airline,number=number)
            ticket = execute(Q['insert_ticket'],key)['lastrowid']
            execute(Q['insert_purchase'],dict(ticket_id=ticket,customer='bob@example.com',
                                             agent_id=None,purchase_date=day))
        execute(Q['waitlist_join'],dict(airline=airline,number=9703,identity='alice@example.com'))
    return friday
