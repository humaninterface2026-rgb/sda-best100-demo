"""把角色模型（assets/chars_vN.json，base64 包著的二進位）壓成較小的 .c3z，網頁載入較快。解開後和原檔逐位元相同。

用法：python tools/pack_chars.py assets/chars_v3.json [--keep c007,c020,c024,c039]
      → 產生 assets/chars_v3.c3z（並檢查能完整還原）。--keep：只放網頁用到的角色（index.html 的 ROSTER / BG_ROSTER），下載更小；
        沒列到的角色在網頁上會讀不到，名單改了要重新產生。
日目更新角色模型（chars_vN.json 有變）時要重新執行一次，否則網頁會讀到舊的模型。

格式（gzip 壓縮後的內容，little-endian）：
  "C3Z1"、u32 原始二進位長度、u32 原 JSON 檔長度、u32 meta 長度、meta（UTF-8 JSON）
  u32 段數、每段 5 個 u32：off、nv、io、ni、u32 旗標
  座標：所有段的 Float32 座標串起來，再把每個 float 的第 0/1/2/3 個位元組分開排（較好壓縮）
  法線：所有段的 Int8 法線串起來（原樣）
  索引：每段的索引改存「和前一個的差」（zigzag + varint）
  其餘：原始二進位裡沒被任何段用到的位元組（通常沒有），以 (位置, 長度, 內容) 存
網頁端的還原在 index.html 的 unpackC3Z。
"""
import sys, os, json, base64, gzip, struct, array

def parts_of(meta):
    out = []
    def walk(o):
        if isinstance(o, dict):
            if "nv" in o and "off" in o and "io" in o: out.append(o)
            for v in o.values(): walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    walk(meta); return out

def pack(src, keep=None):
    js_bytes = open(src, "rb").read(); j = json.loads(js_bytes)
    raw = base64.b64decode(j["b64"]); meta = j["meta"]
    if keep:   # 只留指定的角色；其餘位元組不必傳（偏移量不變，還原後沒用到的地方是 0）
        missing = [k for k in keep if k not in meta]; assert not missing, f"角色模型裡沒有 {missing}"
        meta = {k: meta[k] for k in keep}
    parts = parts_of(meta)
    used = bytearray(len(raw)); pos = bytearray(); nrm = bytearray(); idx = bytearray(); hdr = bytearray()
    for p in parts:
        nv, off, io, ni, w = p["nv"], p["off"], p["io"], p["ni"], (4 if p.get("u32") else 2)
        pos += raw[off:off + nv * 12]; nrm += raw[off + nv * 12:off + nv * 15]
        for k in range(off, off + nv * 15): used[k] = 1
        for k in range(io, io + ni * w): used[k] = 1
        a = array.array("I" if w == 4 else "H"); a.frombytes(raw[io:io + ni * w]); prev = 0
        for v in a:
            d = v - prev; prev = v; z = ((d << 1) ^ (d >> 63)) & 0xFFFFFFFFFFFFFFFF
            while z >= 0x80: idx.append((z & 0x7F) | 0x80); z >>= 7
            idx.append(z)
        hdr += struct.pack("<5I", off, nv, io, ni, 1 if w == 4 else 0)
    n = len(pos) // 4; sh = bytearray(len(pos))
    for k in range(4): sh[k * n:(k + 1) * n] = pos[k::4]
    gaps = bytearray(); k = 0
    if keep:   # 只要還原用到的段落：長度到最後一段為止，不存未使用的位元組
        raw = raw[:max(max(p["off"] + p["nv"] * 15, p["io"] + p["ni"] * (4 if p.get("u32") else 2)) for p in parts)]
        k = len(raw)
    while k < len(raw):
        if not used[k]:
            s = k
            while k < len(raw) and not used[k]: k += 1
            gaps += struct.pack("<II", s, k - s) + raw[s:k]
        else: k += 1
    mb = json.dumps(meta, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    body = (b"C3Z1" + struct.pack("<III", len(raw), len(js_bytes), len(mb)) + mb + struct.pack("<I", len(parts)) + hdr
            + struct.pack("<III", len(sh), len(nrm), len(idx)) + sh + nrm + idx + struct.pack("<I", len(gaps)) + gaps)
    return gzip.compress(body, 9, mtime=0), raw, meta, parts

def unpack(data):
    b = gzip.decompress(data); assert b[:4] == b"C3Z1"
    L, _jl, ml = struct.unpack_from("<III", b, 4); p = 16; meta = json.loads(b[p:p + ml]); p += ml
    np_, = struct.unpack_from("<I", b, p); p += 4; parts = [struct.unpack_from("<5I", b, p + 20 * i) for i in range(np_)]; p += 20 * np_
    ls, ln, li = struct.unpack_from("<III", b, p); p += 12
    sh = b[p:p + ls]; p += ls; nrm = b[p:p + ln]; p += ln; idx = b[p:p + li]; p += li
    out = bytearray(L); n = ls // 4; pos = bytearray(ls)
    for k in range(4): pos[k::4] = sh[k * n:(k + 1) * n]
    pp = pn = q = 0
    for off, nv, io, ni, u32 in parts:
        out[off:off + nv * 12] = pos[pp:pp + nv * 12]; pp += nv * 12
        out[off + nv * 12:off + nv * 15] = nrm[pn:pn + nv * 3]; pn += nv * 3
        a = array.array("I" if u32 else "H"); prev = 0
        for _ in range(ni):
            z = 0; s = 0
            while True:
                c = idx[q]; q += 1; z |= (c & 0x7F) << s; s += 7
                if c < 0x80: break
            d = (z >> 1) ^ -(z & 1); prev += d; a.append(prev)
        out[io:io + len(a) * a.itemsize] = a.tobytes()
    lg, = struct.unpack_from("<I", b, p); p += 4; e = p + lg
    while p < e:
        s, l = struct.unpack_from("<II", b, p); p += 8; out[s:s + l] = b[p:p + l]; p += l
    return bytes(out), meta

if __name__ == "__main__":
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    src = sys.argv[1]; dst = os.path.splitext(src)[0] + ".c3z"
    keep = sys.argv[sys.argv.index("--keep") + 1].split(",") if "--keep" in sys.argv else None
    data, raw, meta, parts = pack(src, keep)
    back, meta2 = unpack(data)
    assert meta2 == meta, "還原後的模型清單和原檔不同"
    if keep:   # 只比對用到的段落
        for p in parts:
            w = 4 if p.get("u32") else 2
            for a, b in ((p["off"], p["off"] + p["nv"] * 15), (p["io"], p["io"] + p["ni"] * w)):
                assert back[a:b] == raw[a:b], "還原結果和原檔不同"
    else:
        assert back == raw, "還原結果和原檔不同"
    open(dst, "wb").write(data)
    print(f"{dst}: {len(data):,} bytes（原 JSON {os.path.getsize(src):,}），角色：{', '.join(meta)}，還原檢查通過")
