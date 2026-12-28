"""Whether the lists of CloudTrail are complete in each Region."""


def add_collection_status(facade, regions):
    # M10-S: preserve API collection completeness independent of an empty
    # trail list. A denied DescribeTrails must never resemble no trails.
    collector = getattr(facade, 'cloudtrail', None)
    statuses = getattr(collector, 'trail_inventory_status', {})
    history = getattr(collector, 'root_history_status', {})
    for name, record in regions.items():
        record['trails_inventory_status'] = statuses.get(name, 'unknown')
        record['root_write_event_history_status'] = history.get(name, 'unknown')
