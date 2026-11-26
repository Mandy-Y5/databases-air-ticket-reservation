"""Translate the preserved student Project 2 seed into the official schema.

Only the fixed bundled INSERT file is parsed, never SQL supplied by a web user.
Unknown dates stay NULL; SHA-256 credentials and original string IDs are preserved
through the compatibility fields/legacy-number map.
"""
import hashlib,re
from decimal import Decimal
from pathlib import Path
from migrate_legacy import copy_records


def split_values(text):
    result=[];start=0;depth=0;quoted=False;i=0
    while i<len(text):
        ch=text[i]
        if ch=="'":
            if quoted and i+1<len(text) and text[i+1]=="'":i+=2;continue
            quoted=not quoted
        elif not quoted:
            if ch=='(':depth+=1
            elif ch==')':depth-=1
            elif ch==',' and depth==0:result.append(text[start:i].strip());start=i+1
        i+=1
    result.append(text[start:].strip());return result


def scalar(value):
    value=value.strip()
    if value.upper()=='NULL':return None
    match=re.fullmatch(r"SHA2\('([^']*)',\s*256\)",value,re.I)
    if match:return hashlib.sha256(match.group(1).encode()).hexdigest()
    if value.startswith("'") and value.endswith("'"):return value[1:-1].replace("''", "'")
    if re.fullmatch(r'-?[0-9]+',value):return int(value)
    if re.fullmatch(r'-?[0-9]+\.[0-9]+',value):return Decimal(value)
    raise ValueError('Unsupported expression in the fixed Project 2 seed.')


def student_records():
    path=Path(__file__).parent/'reference/project2_submission/02_insert_data-2.sql'
    script='\n'.join(line for line in path.read_text().splitlines() if not line.lstrip().startswith('--'))
    data={}
    for statement in script.split(';'):
        statement=statement.strip()
        if not statement or statement.upper().startswith('USE ') or statement.upper() in ('START TRANSACTION','COMMIT'):continue
        match=re.fullmatch(r'INSERT\s+INTO\s+(\w+)\s*\((.*?)\)\s*VALUES\s*(.*)',statement,re.I|re.S)
        if not match:raise ValueError('Only expected INSERT statements may occur in the fixed seed.')
        table,columns,body=match.groups();columns=[x.strip() for x in columns.split(',')]
        for chunk in split_values(body):
            values=[scalar(x) for x in split_values(chunk[1:-1])]
            if len(values)!=len(columns):raise ValueError('Seed row does not match its declared columns.')
            data.setdefault(table,[]).append(dict(zip(columns,values)))
    return data


def import_project2():return copy_records(student_records())
