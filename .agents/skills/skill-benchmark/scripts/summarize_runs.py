"""Summarize recorded runs without guessing missing metrics or launching agents."""
from __future__ import annotations

import argparse
from collections import Counter
import json
import math
from pathlib import Path
import statistics

METRICS = ('pass_rate', 'elapsed_seconds', 'duration_seconds', 'total_tokens')
STATUSES = {'complete', 'timeout', 'error', 'blocked', 'unknown'}


def metric_stats(values: list[float], count: int) -> dict:
    return {
        'observed': len(values), 'missing': count - len(values),
        'mean': statistics.mean(values) if values else None,
        'median': statistics.median(values) if values else None,
        'sample_stddev': statistics.stdev(values) if len(values) > 1 else None,
    }


def summarize(rows: list[dict], candidate: str, baseline: str) -> dict:
    if not isinstance(rows, list) or not candidate or not baseline or candidate == baseline:
        raise ValueError('Expected a run array and distinct named candidate/baseline conditions')
    groups: dict[str, list[dict]] = {}
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get('configuration'), str) or not row['configuration'].strip():
            raise ValueError('Each run needs a nonempty configuration')
        status = row.get('status', 'unknown')
        if status not in STATUSES:
            raise ValueError(f'Unknown status: {status}')
        for key in METRICS:
            value = row.get(key)
            if value is None:
                continue
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
                raise ValueError(f'Invalid nonnegative finite metric: {key}')
            if key == 'pass_rate' and value > 1:
                raise ValueError('pass_rate must be in [0, 1]')
            if key == 'total_tokens' and int(value) != value:
                raise ValueError('total_tokens must be an integer')
            if key == 'duration_seconds' and status != 'complete':
                raise ValueError('Completion duration requires status=complete; use elapsed_seconds for other outcomes')
        if 'eval_id' in row and 'run' in row:
            identity = json.dumps([row['configuration'], row['eval_id'], row['run']], ensure_ascii=False, sort_keys=True)
            if identity in seen:
                raise ValueError('Duplicate configuration/eval_id/run')
            seen.add(identity)
        groups.setdefault(row['configuration'], []).append(row)
    result = {}
    for name, runs in groups.items():
        result[name] = {'runs': len(runs), 'statuses': dict(Counter(r.get('status', 'unknown') for r in runs))}
        for key in METRICS:
            result[name][key] = metric_stats([r[key] for r in runs if r.get(key) is not None], len(runs))
    delta = {}
    for key in METRICS:
        a = result.get(candidate, {}).get(key, {}).get('mean')
        b = result.get(baseline, {}).get(key, {}).get('mean')
        delta[key] = a-b if a is not None and b is not None else None
    return {'format': 1, 'candidate': candidate, 'baseline': baseline, 'configurations': result,
            'delta_candidate_minus_baseline': delta,
            'limitations': ['Descriptive statistics only; no causal or significance claim',
                            'Missing metrics are unknown; tokens are never inferred from characters',
                            'Correctness and evidence must be checked independently']}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runs', type=Path)
    parser.add_argument('--candidate', required=True)
    parser.add_argument('--baseline', required=True)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    rows = json.loads(args.runs.read_text(encoding='utf-8-sig'))
    report = summarize(rows, args.candidate, args.baseline)
    if args.output.resolve() == args.runs.resolve():
        raise ValueError('Output cannot overwrite input evidence')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    print(f"Summarized {len(rows)} recorded runs; no model or network calls.")


if __name__ == '__main__':
    main()
