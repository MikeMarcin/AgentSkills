from editions import bind


def front_desk(site, inventory):
    return bind(site, inventory, list(inventory))


def school(site, inventory, lesson):
    return bind(site, inventory, lesson)
