"""Whether the list of recorders is complete in each Region."""


def add_collection_status(facade, regions):
    # A denied inventory must not look like a Region without a recorder.
    statuses = getattr(getattr(facade, 'config', None), 'recorder_inventory_status', {})
    for name, record in regions.items():
        record['recorders_inventory_status'] = statuses.get(name, 'unknown')
