"""Verify the public data files and their statistical relationships."""
import argparse
import collections
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
SNAPSHOTS = {'longrun-D2': 'historical_longrun', 'longrun-D3': 'historical_longrun',
             'cm-once': 'historical_oneoff', 'mxy-once': 'historical_oneoff',
             'cm-demo-synthetic': 'synthetic_fixture'}
FILES = {'capability.json', 'canary.json', 'channel_inventory.csv', 'provenance.json', 'development_history.json'} | {
    f'snapshots/{name}.json' for name in SNAPSHOTS}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def keys(value, expected, name):
    require(isinstance(value, dict) and set(value) == set(expected.split()), f'Unexpected fields: {name}')


def read(path):
    return json.loads((DATA / path).read_text(encoding='utf-8'))


def counts(block, total, label):
    require(all(type(value) is int and value >= 0 for value in block.values()), f'Invalid count: {label}')
    require(sum(block.values()) == total, f'Count mismatch: {label}')


def close(a, b):
    return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9)


def verify_capability():
    cap = read('capability.json')
    keys(cap, 'as_of_commit channels channel_types channel_categories reportable_rules loaded_rules supporting_rules rule_categories rules_with_tests channel_contributions', 'capability')
    with (DATA/'channel_inventory.csv').open(encoding='utf-8', newline='') as stream:
        reader = csv.DictReader(stream)
        require(reader.fieldnames == ['channel','category','category_label'], 'Unexpected inventory columns')
        inventory = list(reader)
    require(len(inventory) == len({row['channel'] for row in inventory}) == cap['channels'], 'Channel inventory count mismatch')
    category_counts, category_labels = {}, {}
    for group in cap['channel_categories']:
        keys(group, 'kind label count', 'channel category')
        category_counts[group['kind']] = group['count']
        category_labels[group['kind']] = group['label']
    require(dict(collections.Counter(row['category'] for row in inventory)) == category_counts, 'Channel category count mismatch')
    require(all(row['category_label'] == category_labels[row['category']] for row in inventory), 'Channel category label mismatch')
    require(len(category_counts) == cap['channel_types'], 'Channel type count mismatch')
    for group in cap['rule_categories']:
        keys(group, 'id name count', 'rule category')
    require(sum(row['count'] for row in cap['rule_categories']) == cap['reportable_rules'], 'Rule count mismatch')
    require(cap['loaded_rules'] == cap['reportable_rules'] + cap['supporting_rules'], 'Loaded rule count mismatch')
    require(cap['rules_with_tests'] <= cap['reportable_rules'], 'Rule test coverage mismatch')
    for contributor in cap['channel_contributions']:
        keys(contributor, 'github channels', 'channel contributor')
    require(sum(row['channels'] for row in cap['channel_contributions']) == cap['channels'], 'Contribution count mismatch')
    return cap


def verify_delay(block, name):
    keys(block, 'n min p50 p90 p95 max within', name)
    labels = ['≤ 1 分钟','≤ 5 分钟','≤ 15 分钟','≤ 1 小时','≤ 24 小时']
    require(set(block['within']) == set(labels), f'Unexpected delay buckets: {name}')
    values = [block['within'][label] for label in labels]
    require(values == sorted(values) and all(0 <= x <= block['n'] for x in values), f'Incorrect cumulative delay counts: {name}')
    quantiles = [block[key] for key in ('min','p50','p90','p95','max')]
    if block['n']:
        require(all(isinstance(x, (int,float)) and x >= 0 for x in quantiles) and quantiles == sorted(quantiles), f'Incorrect quantiles: {name}')
    else:
        require(all(x is None for x in quantiles), f'Unexpected quantiles for empty sample: {name}')


def verify_precision(precision, name):
    if precision is None:
        return
    keys(precision, 'n tiers', name)
    require(set(precision['tiers']) == {'全部抽样','高置信(≥0.7)','中低置信(<0.7)'}, f'Unexpected precision tiers: {name}')
    for label, tier in precision['tiers'].items():
        allowed = {'n','tp','fp','test','unsure','precision','ci95'}
        require(set(tier) in (allowed, allowed | {'format_precision','format_ci95'}), f'Unexpected precision fields: {name}')
        counts({k:tier[k] for k in ('tp','fp','test','unsure')},tier['n'],f'{name}/{label}')
        denominator = tier['n'] - tier['unsure']
        require((tier['precision'] is None if denominator == 0 else close(tier['precision'], tier['tp']/denominator)), f'Precision mismatch: {name}/{label}')
        if 'format_precision' in tier:
            expected = (tier['tp']+tier['test'])/denominator if denominator else None
            require(tier['format_precision'] is None if expected is None else close(tier['format_precision'],expected), f'Format precision mismatch: {name}/{label}')
        for field in ('ci95','format_ci95'):
            if field in tier:
                require(len(tier[field]) == 2 and 0 <= tier[field][0] <= tier[field][1] <= 1, f'Invalid interval: {name}/{label}')
    all_tier = precision['tiers']['全部抽样']
    require(all_tier['n'] == precision['n'], f'Precision sample count mismatch: {name}')
    for field in ('n','tp','fp','test','unsure'):
        require(all_tier[field] == precision['tiers']['高置信(≥0.7)'][field]+precision['tiers']['中低置信(<0.7)'][field], f'Precision stratum mismatch: {name}')


def verify_snapshot(name, evidence_type):
    snap = read(f'snapshots/{name}.json')
    keys(snap, 'snapshot evidence_type generated_at window claimed observed findings delay precision canary channel_status_by_type', name)
    require(snap['snapshot'] == name and snap['evidence_type'] == evidence_type, f'Snapshot type mismatch: {name}')
    keys(snap['window'], 'start end uptime_hours span_hours', name)
    keys(snap['claimed'], 'channels kinds rules', name)
    keys(snap['observed'], 'channels_ran channels_with_docs channels_with_findings channels_error_only kinds_ran rules_hit docs_scanned', name)
    keys(snap['findings'], 'total high mid low paired by_category by_severity by_kind', name)
    o, f, d = snap['observed'], snap['findings'], snap['delay']
    require(0 <= o['channels_with_findings'] <= o['channels_with_docs'] <= o['channels_ran'] <= snap['claimed']['channels'], f'Coverage mismatch: {name}')
    for key in ('by_category','by_kind','by_severity'):
        counts(f[key],f['total'],f'{name}/{key}')
    counts({k:f[k] for k in ('high','mid','low')},f['total'],name)
    status = collections.Counter()
    for row in snap['channel_status_by_type'].values():
        require(set(row) <= {'有数据','无新增','有错误','未运行'}, f'Unexpected channel status: {name}')
        status.update(row)
    require(sum(status.values()) == snap['claimed']['channels'] and status['有数据'] == o['channels_with_docs'] and sum(status.values())-status['未运行'] == o['channels_ran'], f'Channel state mismatch: {name}')
    keys(d, 'live live_high backfill_n noleak_n', name)
    verify_delay(d['live'],name)
    verify_delay(d['live_high'],name+'/high')
    require(d['live']['n']+d['backfill_n']+d['noleak_n'] == f['total'], f'Delay population mismatch: {name}')
    require(d['live_high']['n'] <= min(d['live']['n'],f['high']), f'High confidence delay count mismatch: {name}')
    verify_precision(snap['precision'],name)
    if snap['canary'] is not None:
        keys(snap['canary'],'n found min p50 p90 max',name+'/canary')
    return snap


def verify_canary(d3):
    c = read('canary.json')
    keys(c, 'evidence_type summary trials', 'canary')
    keys(c['summary'], 'n found min median max', 'canary summary')
    require(c['evidence_type'] == 'controlled_synthetic_canary', 'Canary type mismatch')
    for i, trial in enumerate(c['trials'], 1):
        keys(trial, 'trial detected delay_seconds', 'canary trial')
        require(trial['trial'] == i and trial['detected'] == (trial['delay_seconds'] is not None), 'Canary trial mismatch')
    successes = [trial['delay_seconds'] for trial in c['trials'] if trial['detected']]
    require(len(c['trials']) == c['summary']['n'] == d3['canary']['n'] and len(successes) == c['summary']['found'] == d3['canary']['found'], 'Canary count mismatch')
    if successes:
        require(close(min(successes),c['summary']['min']) and close(max(successes),c['summary']['max']), 'Canary delay range mismatch')


def verify_provenance(cap):
    data = read('provenance.json')
    keys(data, 'source_commit source_date source_files export_scope', 'provenance')
    require(data['source_commit'] == cap['as_of_commit'], 'Source revision mismatch')
    for row in data['source_files']:
        keys(row, 'path sha256', 'source file')
        require(len(row['sha256']) == 64 and all(c in '0123456789abcdef' for c in row['sha256']), 'Invalid source hash')


def verify_development_history():
    data = read('development_history.json')
    keys(data, 'archived_on pull_requests workflow_runs source_files', 'development history')
    prs = data['pull_requests']
    keys(prs, 'total merged open closed_unmerged merged_by_contributor', 'pull requests')
    require(prs['total'] == prs['merged'] + prs['open'] + prs['closed_unmerged'], 'PR total mismatch')
    counts(prs['merged_by_contributor'], prs['merged'], 'merged PR contributions')
    runs = data['workflow_runs']
    keys(runs, 'total outcomes by_workflow', 'workflow runs')
    counts(runs['outcomes'], runs['total'], 'workflow outcomes')
    combined = collections.Counter()
    for outcomes in runs['by_workflow'].values():
        combined.update(outcomes)
    require(dict(combined) == runs['outcomes'], 'Workflow breakdown mismatch')
    for source in data['source_files']:
        keys(source, 'path sha256', 'development metadata source')
        require(len(source['sha256']) == 64 and all(c in '0123456789abcdef' for c in source['sha256']), 'Invalid development source hash')


def manifest():
    return ''.join(f'{hashlib.sha256((DATA / name).read_bytes()).hexdigest()}  {name}\n' for name in sorted(FILES))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--write-manifest', action='store_true', help='update public file checksums after an authorized data revision')
    args = parser.parse_args()
    actual = {p.relative_to(DATA).as_posix() for p in DATA.rglob('*') if p.is_file()}
    require(actual - {'SHA256SUMS'} == FILES, 'Unexpected or missing public data file')
    cap = verify_capability()
    snapshots = {name:verify_snapshot(name,kind) for name,kind in SNAPSHOTS.items()}
    verify_canary(snapshots['longrun-D3'])
    verify_provenance(cap)
    verify_development_history()
    path = DATA/'SHA256SUMS'
    expected = manifest()
    if args.write_manifest:
        path.write_text(expected,encoding='utf-8')
    require(path.read_text(encoding='utf-8') == expected, 'Public data SHA-256 manifest mismatch')
    print(f'Verified {len(FILES)} public data files, {len(SNAPSHOTS)} snapshots, capability and canary statistics.')


if __name__ == '__main__':
    main()
