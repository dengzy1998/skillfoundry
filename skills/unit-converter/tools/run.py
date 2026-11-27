import json, sys

def main():
    data = json.load(sys.stdin)
    v = float(data["value"]); f = data["from_unit"]; t = data["to_unit"]
    length = {"mm": 0.001, "cm": 0.01, "m": 1.0, "km": 1000.0, "in": 0.0254, "ft": 0.3048, "mi": 1609.344}
    mass = {"g": 0.001, "kg": 1.0, "lb": 0.45359237, "oz": 0.028349523125}
    def conv(table, v, f, t):
        return v * table[f] / table[t]
    if f in length and t in length:
        out = conv(length, v, f, t)
    elif f in mass and t in mass:
        out = conv(mass, v, f, t)
    elif f in ("C", "F", "K") and t in ("C", "F", "K"):
        c = v if f == "C" else (v - 32) * 5 / 9 if f == "F" else v - 273.15
        out = c if t == "C" else c * 9 / 5 + 32 if t == "F" else c + 273.15
    else:
        print(json.dumps({"error": "unsupported conversion"}))
        raise SystemExit(2)
    print(json.dumps({"value": round(out, 6), "unit": t}))

if __name__ == "__main__":
    main()
