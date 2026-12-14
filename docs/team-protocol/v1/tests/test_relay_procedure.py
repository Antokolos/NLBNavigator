"""Offline procedure model. No real trust, intake or effects."""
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
BASE = 'https://github.com/example/private-messages/blob/' + '1' * 40 + '/messages/2030/01/'


def fixture(role):
    msg = json.loads(STATUS.read_bytes())
    msg.update(recipient=role, sender='developer' if role == 'reviewer' else 'reviewer')
    return json.dumps(msg).encode(), BASE + legacy_name(msg)


def legacy_name(msg):
    return '--'.join(msg[k] for k in ('recipient', 'task_id', 'message_type', 'message_id')) + '.json'


def receive(role, text, url, raw, journal, *, expected_url, expected_digest,
            relay_trusted=True, permission=True, known_effect=True,
            adapter=False, adapter_trusted=True):
    if adapter:
        if not adapter_trusted:
            return 'adapter_untrusted'
    else:
        if not relay_trusted:
            return 'relay_untrusted'
        label = f'Переслать NLB {role.title()}'
        markdown = re.fullmatch(r'\[\*\*(Переслать NLB \w+)\*\*\]\(([^()]+)\)', text)
        if markdown:
            if markdown.groups() != (label, url):
                return 'clarify'
        elif text != url:
            if re.fullmatch(r'https://\S+(?:\s+https://\S+)+', text):
                return 'clarify'
            if text.startswith('Переслать NLB ') or re.fullmatch(r'\[https://[^\]]+\]\(.+\)', text):
                return 'clarify'
            return 'inert'
    if not re.fullmatch(re.escape(BASE) + r'[a-z0-9_.-]+\.json', url):
        return 'invalid_url'
    try:
        msg = parse_message(raw, VALIDATOR)
    except InvalidMessage:
        return 'invalid_envelope'
    if msg['recipient'] != role:
        return 'wrong_recipient'
    if msg['sender'] != ('developer' if role == 'reviewer' else 'reviewer'):
        return 'wrong_sender'
    if url != expected_url or url != BASE + legacy_name(msg):
        return 'path_mismatch'
    if not known_effect:
        return 'unknown_effect'
    digest = hashlib.sha256(raw).hexdigest()
    state = json.loads(journal.read_text()) if journal.exists() else {'receipts': {}, 'effects': 0}
    key = msg['message_id']
    if key in state['receipts']:
        return 'replay' if state['receipts'][key] == [url, digest] else 'receipt_conflict'
    if digest != expected_digest:
        return 'digest_mismatch'
    if not permission:
        return 'permission_missing'
    state['receipts'][key] = [url, digest]
    state['effects'] += 1  # Simulated effect only.
    journal.write_text(json.dumps(state))
    return 'admitted'


class RelayProcedure(unittest.TestCase):
    def test_three_roles_both_orders_across_restart(self):
        for role in ('reviewer', 'developer', 'tester'):
            raw, url = fixture(role)
            forms = (url, f'[**Переслать NLB {role.title()}**]({url})')
            for first, repeat in (forms, forms[::-1]):
                with self.subTest(role=role, first=first), tempfile.TemporaryDirectory() as tmp:
                    journal = Path(tmp) / 'journal.json'
                    anchors = dict(expected_url=url, expected_digest=hashlib.sha256(raw).hexdigest())
                    self.assertEqual(receive(role, first, url, raw, journal, **anchors), 'admitted')
                    before = journal.read_bytes()
                    state = json.loads(before)
                    self.assertEqual((len(state['receipts']), state['effects']), (1, 1))
                    self.assertEqual(receive(role, repeat, url, raw, Path(str(journal)), **anchors), 'replay')
                    self.assertEqual(receive(role, repeat, url, raw+b' ', journal, **anchors), 'receipt_conflict')
                    self.assertEqual(journal.read_bytes(), before)

    def test_single_guard_negatives_have_passing_controls(self):
        raw, url = fixture('developer')
        anchors = dict(expected_url=url, expected_digest=hashlib.sha256(raw).hexdigest())
        cases = [('relay_untrusted', {}, dict(relay_trusted=False)),
                 ('unknown_effect', {}, dict(known_effect=False)),
                 ('permission_missing', {}, dict(permission=False)),
                 ('adapter_untrusted', dict(adapter=True), dict(adapter_trusted=False)),
                 ('digest_mismatch', {}, dict(expected_digest='0'*64))]
        for reason, mode, change in cases:
            with self.subTest(reason=reason), tempfile.TemporaryDirectory() as tmp:
                j = Path(tmp) / 'negative'
                text = '' if mode else url
                self.assertEqual(receive('developer', text, url, raw, Path(tmp)/'positive',
                                         **anchors, **mode), 'admitted')
                self.assertEqual(receive('developer', text, url, raw, j, **(anchors | mode | change)), reason)
                self.assertFalse(j.exists())

    def test_exact_path_and_presentation(self):
        raw, url = fixture('developer')
        foreign, foreign_url = fixture('tester')
        digest = hashlib.sha256(raw).hexdigest()
        with tempfile.TemporaryDirectory() as tmp:
            j = Path(tmp)/'journal'
            for text, destination, reason in (
                (url+'\n'+url, url, 'clarify'),
                ('> '+url, url, 'inert'),
                ('Full response\n'+url, url, 'inert'),
                ('Internal handoff\n'+url, url, 'inert'),
                (f'[**Переслать NLB Tester**]({url})', url, 'clarify'),
                (f'[{url}]({url}x)', url+'x', 'clarify'),
                (f'[{url}]({foreign_url})', foreign_url, 'clarify'),
                (BASE, BASE, 'invalid_url'),
                (url.replace('/blob/', '/tree/'), url.replace('/blob/', '/tree/'), 'invalid_url'),
                (url.replace('1'*40,'main'), url.replace('1'*40,'main'), 'invalid_url'),
                (url.replace('github.com','example.invalid'), url.replace('github.com','example.invalid'), 'invalid_url'),
            ):
                with self.subTest(reason=reason, text=text):
                    self.assertEqual(receive('developer',text,destination,raw,j,
                                             expected_url=url,expected_digest=digest),reason)
            for token, alternate in (('developer','tester'), ('fixture.nlb.protocol-87','other'),
                                     ('--status--','--result--'), ('000000000003','000000000099')):
                wrong = url.replace(token, alternate)
                self.assertNotEqual(wrong, url)
                self.assertEqual(receive('developer',wrong,wrong,raw,j,expected_url=wrong,
                                         expected_digest=digest),'path_mismatch')
            self.assertEqual(receive('developer',foreign_url,foreign_url,foreign,j,expected_url=foreign_url,
                                     expected_digest=hashlib.sha256(foreign).hexdigest()),'wrong_recipient')
            self.assertFalse(j.exists())
