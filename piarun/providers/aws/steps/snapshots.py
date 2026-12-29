"""When volumes were last copied."""
from piarun.providers.aws.steps.walk import reported


def date_last_snapshots(data):
    for name, region in data.services['ec2']['regions'].items():
        with reported(f'The snapshots of the volumes in {name}'):
            _date_last_snapshots(region)


def _date_last_snapshots(region):
    completed = {}
    for snapshot in region['snapshots'].values():
        volume, state = snapshot['volume_id'], snapshot['state']
        if state == 'completed':
            completed.setdefault(volume, []).append(snapshot['start_time'])
    for key, volume in region['volumes'].items():
        volume['LastSnapshotDate'] = max(completed.get(key, []), key=str, default=None)
