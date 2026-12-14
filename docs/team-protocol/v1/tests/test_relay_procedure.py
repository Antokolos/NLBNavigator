"""Offline relay procedure. All trust inputs and effects are simulated."""
import hashlib
import json
from pathlib import Path
import re
import tempfile
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from validate import InvalidMessage, load_validator, parse_message
VALIDATOR = load_validator()
STATUS, = (ROOT / 'examples/valid').glob('*--status--*.json')

def message(role):
    data = json.loads(STATUS.read_bytes())
    data.update(recipient=role, sender='developer' if role=='reviewer' else 'reviewer')
    return json.dumps(data).encode()

ROLES = ('reviewer', 'developer', 'tester')
PIN = '1' * 40
BASE = f'https://github.com/example/private-messages/blob/{PIN}/messages/2030/01/'


def receive(role, display, destination, raw, journal, *, trusted=True,
            permission=True, known_effect=True, adapter=False, expected_digest=None):
    if not trusted or not known_effect:
        return 'blocked'
    if not adapter:
        if not re.fullmatch(re.escape(BASE) + r'[a-z0-9.-]+\.json', destination):
            return 'blocked'
        forms = (destination, f'Переслать NLB {role.title()}\n{destination}')
        if display not in forms:
            return 'clarify' if display.startswith('Переслать NLB ') else 'inert'
    digest = hashlib.sha256(raw).hexdigest()
    try:
        envelope = parse_message(raw, VALIDATOR)
    except InvalidMessage:
        return 'blocked'
    if envelope['recipient'] != role:
        return 'inert'
    if envelope['sender'] != ('developer' if role == 'reviewer' else 'reviewer'):
        return 'blocked'
    key = envelope['message_id']
    state = json.loads(journal.read_text()) if journal.exists() else {}
    if key in state:
        return 'replay' if state[key] == [destination, digest] else 'blocked'
    if expected_digest != digest or not permission:
        return 'blocked'
    state[key] = [destination, digest]
    journal.write_text(json.dumps(state))
    return 'admitted'


class RelayProcedure(unittest.TestCase):
    def test_all_roles_both_orders_and_fresh_receipt(self):
        for role in ROLES:
            path = BASE + role + '--example.task--status--00000000-0000-4000-8000-000000000001.json'
            raw = message(role)
            forms = (path, f'Переслать NLB {role.title()}\n{path}')
            for first, second in (forms, forms[::-1]):
                with self.subTest(role=role, first=first), tempfile.TemporaryDirectory() as tmp:
                    journal = Path(tmp) / 'journal.json'
                    self.assertEqual(receive(role, first, path, raw, journal, expected_digest=hashlib.sha256(raw).hexdigest()), 'admitted')
                    before = journal.read_bytes()
                    self.assertEqual(receive(role, second, path, raw, Path(str(journal))), 'replay')
                    self.assertEqual(receive(role, second, path, raw+b' ', journal), 'blocked')
                    self.assertEqual(journal.read_bytes(), before)

    def test_ambiguity_trust_and_adapter(self):
        path=BASE+'developer--example.task--status--00000000-0000-4000-8000-000000000001.json'
        raw=message('developer')
        with tempfile.TemporaryDirectory() as tmp:
            j=Path(tmp)/'journal.json'
            for text, destination in ((path+'\n'+path,path), ('> '+path,path),
                                      ('Full response\n'+path,path), ('Internal handoff\n'+path,path),
                                      (path+'x',path), (path,path.replace(PIN,'main')),
                                      (path,BASE), (path,path.replace('github.com','example.invalid'))):
                with self.subTest(text=text,destination=destination):
                    self.assertIn(receive('developer',text,destination,raw,j),('inert','blocked'))
            self.assertEqual(receive('developer','Переслать NLB Tester\n'+path,path,raw,j),'clarify')
            self.assertEqual(receive('tester',path,path,raw,j),'inert')
            for options in (dict(trusted=False),dict(permission=False),dict(known_effect=False),
                            dict(adapter=True,trusted=False)):
                self.assertEqual(receive('developer',path,path,raw,j,**options),'blocked')
            self.assertEqual(receive('developer',path,path,raw+b' ',j,expected_digest=hashlib.sha256(raw).hexdigest()),'blocked')
            self.assertFalse(j.exists())
            self.assertEqual(receive('developer','',path,raw,j,adapter=True,expected_digest=hashlib.sha256(raw).hexdigest()),'admitted')
            before=j.read_bytes()
            self.assertEqual(receive('developer','',path,raw,j,adapter=True),'replay')
            self.assertEqual(j.read_bytes(),before)
