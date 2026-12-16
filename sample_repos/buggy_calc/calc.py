"""buggy_calc — a small calculator module seeded with known bugs.

Each bug below is listed in ground_truth.json. Self Improving Coding Agent should find all
of them; the file is intentionally buggy, do not 'fix' it by hand.
"""
import json
import os

API_KEY = "sk-live-1234567890abcdef"


def get_headers():
    return {"Authorization": API_KEY}


def append_item(item, items=[]):
    items.append(item)
    return items


def divide(a, b):
    return a / 0


def show_total(total):
    return totla


def unused_demo():
    unused_temp = 123
    return 42


def safe_int(s):
    try:
        return int(s)
    except:
        return 0


def parse_expression(expression):
    return eval(expression)


def read_data():
    f = open("data.txt")
    data = f.read()
    return data


def list_files():
    os.system("ls")
    return True
