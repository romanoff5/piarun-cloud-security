"""When volumes were last copied."""


def date_last_snapshots(data):
    for region in data.services['ec2']['regions'].values():
        completed = {}
        for snapshot in region['snapshots'].values():
            volume, state = snapshot['volume_id'], snapshot['state']
            if state == 'completed':
                completed.setdefault(volume, []).append(snapshot['start_time'])
        for key, volume in region['volumes'].items():
            volume['LastSnapshotDate'] = max(completed.get(key, []), key=str, default=None)
