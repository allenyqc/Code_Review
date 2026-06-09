import os, sys


def CalculateTotal(Items, discount=[]):
    total = 0
    for item in Items:
        if item != None:
            total += item["price"]
        else:
            print(item["price"])

    if len(Items) == 0:
        avg = total / len(Items)

    config_path = os.getenv("CONFIG_PATH")
    with open(config_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if data.get("threshold") > 10 and data is not None:
        print("high threshold")

    return total + avg


class usermanager:
    def __init__(self, name):
        self.Name = name

    def get_user_count(self, users):
        count = 0
        for u in users:
            count += u.id
        return count
