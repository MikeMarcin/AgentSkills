import json


def bind(site, inventory, order):
    cards = [inventory[key] for key in order]
    titles = {row['title']: key for key, row in inventory.items()}
    pending = site.with_suffix('.new')
    pending.write_text(json.dumps([cards, titles]))
    pending.replace(site)


def open_visit(site):
    return json.loads(site.read_text())
