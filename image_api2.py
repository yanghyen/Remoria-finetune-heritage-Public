# fetch_khs_nt_and_treasure_exact_only.py
import os, csv, math, time, hashlib, requests, re
from xml.etree import ElementTree as ET
# -*- coding: utf-8 -*-

# import ipdb

LIST_URL = "https://www.khs.go.kr/cha/SearchKindOpenapiList.do"
IMG_URL  = "https://www.khs.go.kr/cha/SearchImageOpenapi.do"

BASE_DIR = "./khs3_data"
SAVE_DIR = os.path.join(BASE_DIR, "khs_images_exact")
CSV_PATH = os.path.join(BASE_DIR, "khs_exact_caption.csv")

os.makedirs(SAVE_DIR, exist_ok=True) 

TARGET_TYPES = {"국보", "보물"}  # ì íë¬¸íì ì° ì¤ ì´ ë ì¢ë¥ë§
PAGE_UNIT = 100                  # ëª©ë¡ API íì´ì§ë¹ í­ëª© ì
MAX_ITEMS = 300             # Noneì´ë©´ ì ì²´, ì«ì ì§ì  ì ìí(ì: 1000)
IMAGES_PER_ITEM = 3             # â ë¬¸íì¬ë¹ ìµë ëª ì¥ ë°ìì§ ì¤ì 
SLEEP = 0.15                    # ìë² ììì ëê¸°

os.makedirs(SAVE_DIR, exist_ok=True)

def get_xml(url: str, params: dict) -> ET.Element:
    r = requests.get(url, params=params, timeout=20)
    r.raise_for_status()
    return ET.fromstring(r.text)

def download(url: str) -> str | None:
    try:
        r = requests.get(url, timeout=30)
        r.raise_for_status()
        ext = os.path.splitext(url.split("?")[0])[-1].lower()
        if ext not in (".jpg", ".jpeg", ".png", ".webp"):
            ext = ".jpg"
        h = hashlib.sha1(url.encode("utf-8")).hexdigest()[:16]
        path = os.path.join(SAVE_DIR, f"{h}{ext}")
        with open(path, "wb") as f:
            f.write(r.content)
        # ëë¬´ ìì íì¼ì ì ì¸(íìì ì¡°ì )
        if os.path.getsize(path) < 25_000:
            os.remove(path)
            return None
        return path
    except Exception:
        return None

def collect_images(ccbaKdcd: str, ccbaAsno: str, ccbaCtcd: str, title_kr: str, limit: int = IMAGES_PER_ITEM):
    """
    í´ë¹ ë¬¸íì¬ì ì´ë¯¸ì§ ì¤ìì ì ëª©(íê¸ëª)ê³¼
    - ì í ì¼ì¹(ccimDesc == title) ì°ì 
    - í¬í¨(ccimDesc ìì title í¬í¨) ì°¨ì 
    - ëë¨¸ì§
    ìì¼ë¡ ì ë ¬í´ ìµë limitì¥ ë°í.
    ë°íê°: List[Tuple[url, desc]]
    """
    root = get_xml(IMG_URL, {"ccbaKdcd": ccbaKdcd, "ccbaAsno": ccbaAsno, "ccbaCtcd": ccbaCtcd})
    title_clean = (title_kr or "").strip()

    candidates = []
    for it in root.findall("item"):
        urls  = [e.text.strip() for e in it.findall("imageUrl") if e is not None and e.text]
        descs = [e.text.strip() for e in it.findall("ccimDesc") if e is not None and e.text]
        for i, u in enumerate(urls):
            if not u:
                continue
            d = (descs[i] if i < len(descs) else (descs[-1] if descs else "")).strip()
            # ì°ì ìì: 0(ì íì¼ì¹) < 1(ë¶ë¶ì¼ì¹) < 2(ê¸°í)
            if "정면" in d:
                prio = 0
            elif d == title_clean and title_clean:
                prio = 1
            elif "전경" in d:
                prio = 2
            elif title_clean and title_clean in d:
                prio = 3
            else:
                prio = 4
            
            if any(bad in d for bad in ["시장", "전차", "배경"]):
                prio += 1

            candidates.append((prio, u, d))


    # ì°ì ìì ì ë ¬ + URL ì¤ë³µ ì ê±° + ìí(limit)
    seen = set()
    picked = []
    for prio, u, d in sorted(candidates, key=lambda x: x[0]):
        if u in seen:
            continue
        picked.append((u, d))
        seen.add(u)
        if len(picked) >= limit:
            break
    return picked

def iter_treasure_items():
    """
    ëª©ë¡ API ì ì²´ íì´ì§ë¥¼ ìííë©° êµ­ë³´/ë³´ë¬¼ë§ yield.
    """
    root = get_xml(LIST_URL, {"pageUnit": PAGE_UNIT, "pageIndex": 1})
    total_cnt = int(root.findtext("totalCnt") or "0")
    total_pages = math.ceil(total_cnt / PAGE_UNIT)

    yielded = 0
    for page in range(1, total_pages + 1):
        root = get_xml(LIST_URL, {"pageUnit": PAGE_UNIT, "pageIndex": page})
        for it in root.findall("item"):
            ccma = (it.findtext("ccmaName") or "").strip()
            if ccma not in TARGET_TYPES:
                continue
            ccbaMnm1 = (it.findtext("ccbaMnm1") or "").strip()
            ccbaKdcd = (it.findtext("ccbaKdcd") or "").strip()
            ccbaCtcd = (it.findtext("ccbaCtcd") or "").strip()
            ccbaAsno = (it.findtext("ccbaAsno") or "").strip()
            if not (ccbaMnm1 and ccbaKdcd and ccbaCtcd and ccbaAsno):
                continue
            yield {
                "type": ccma, "title": ccbaMnm1,
                "ccbaKdcd": ccbaKdcd, "ccbaCtcd": ccbaCtcd, "ccbaAsno": ccbaAsno
            }
            yielded += 1
            if MAX_ITEMS and yielded >= MAX_ITEMS:
                return
        time.sleep(SLEEP)

def clean_title(title: str) -> str:
    if not title:
        return ""
    title = re.sub(r"\([^)]*\)", "", title).strip()
    title = re.sub(r"\d+\w*", "", title)
    print("----------------------------------")
    print(title)
    print("----------------------------------")
    parts = title.split()
    remove_words = {"동·서", "1", "2", "3", "4", "5", "6","7","8","9","0", ",", ".", "~", "\"", "\'", "국보", "주본", "권"}
    parts = [p for p in parts if p not in remove_words]
    print(parts)
    if len(parts) > 2:
        parts = parts[-2:]
    remove_words = {"및", "앞", "뒤", "동", "서", "남", "북", "서울", "경주", ",", ".", "~", "\"", "\'"}
    parts = [p for p in parts if p not in remove_words]
    print("----------------------------------")
    print(parts)
    print("----------------------------------")

    return " ".join(parts)



def main():
    rows = [("image", "caption")]
    kept, scanned = 0, 0

    # APIìì ë°ì´í° ë°ìì¤ê¸°
    grouped_items = {}  # ê·¸ë£¹ í¤ -> cleaned title
    for meta in iter_treasure_items():
        group_key = (meta["ccbaKdcd"], meta["ccbaAsno"], meta["ccbaCtcd"])
        if group_key not in grouped_items:
            grouped_items[group_key] = clean_title(meta["title"])

        scanned += 1
        pairs = collect_images(meta["ccbaKdcd"], meta["ccbaAsno"], meta["ccbaCtcd"], meta["title"], IMAGES_PER_ITEM)
        print(pairs)
        if not pairs:
            continue

        caption_cleaned = grouped_items[group_key]

        for url, desc in pairs:
            path = download(url)
            if not path:
                continue
            rows.append((path, caption_cleaned))
            kept += 1
            time.sleep(SLEEP)

        if scanned % 50 == 0:
            print(f"[scan={scanned}] kept={kept}")

    with open(CSV_PATH, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(rows)

    print(f"\n[DONE] CSV saved: {CSV_PATH} (rows={len(rows)-1})")
    print(f"images dir: {SAVE_DIR}, kept={kept}, scanned={scanned}")


if __name__ == "__main__":
    main()

