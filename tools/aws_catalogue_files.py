"""Read the operations in the catalogue of AWS services as files. Importing the package would load the SDK."""
import json
from pathlib import Path

CATALOGUE = Path(__file__).resolve().parents[1] / 'piarun/providers/aws/catalogue'


def read_catalogue(folder=CATALOGUE):
    """The operations of all services, and the notes of common.json."""
    common, *services = [json.loads(file.read_text(encoding='utf-8'))
                         for file in (folder / 'common.json', *sorted((folder / 'services').glob('*.json')))]
    operations = [item for part in (common, *services) for item in part.get('operations', {}).items()]
    if len(operations) != len(dict(operations)):
        raise ValueError('Two services have the same operation')
    return {**common, 'operations': dict(sorted(operations))}
