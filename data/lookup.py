import sys
import bisect
import ipaddress
import pandas as pd

INPUT_FILE = "dbip-city-lite-2026-10.csv"
COLS = ["ip_start", "ip_end", "continent", "country",
        "region", "city", "lat", "lon"]


def load():
    df = pd.read_csv(INPUT_FILE, names=COLS, header=None, dtype=str)
    is_v6 = df["ip_start"].str.contains(":", regex=False)
    data = {}
    for v, part in ((4, df[~is_v6]), (6, df[is_v6])):
        starts = [int(ipaddress.ip_address(s)) for s in part["ip_start"]]
        ends = [int(ipaddress.ip_address(e)) for e in part["ip_end"]]
        order = sorted(range(len(starts)), key=starts.__getitem__)
        rows = part.reset_index(drop=True)
        data[v] = (
            [starts[i] for i in order],
            [ends[i] for i in order],
            rows.iloc[order].reset_index(drop=True),
        )
    return data


def lookup(ip_str, data):
    try:
        ip = ipaddress.ip_address(ip_str.strip())
    except ValueError:
        return f"{ip_str}: not a valid IP address"

    starts, ends, rows = data[ip.version]
    n = int(ip)
    pos = bisect.bisect_right(starts, n) - 1
    if pos >= 0 and n <= ends[pos]:
        r = rows.iloc[pos]
        return (f"{ip}: {r['city']}, {r['region']}, {r['country']} "
                f"(lat {r['lat']}, lon {r['lon']})")
    return f"{ip}: no record found"


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python lookup.py <ip> [<ip> ...]")
        sys.exit(1)
    data = load()
    for arg in sys.argv[1:]:
        print(lookup(arg, data))