STOP_WORDS = [
    "tôi", "bị", "đang", "có", "là", "và", "hay",
    "rất", "thì", "ở", "trong", "một", "những",
    "cho", "với", "khi", "này"
]

def tach_tu_khoa(cau_hoi: str) -> str:
    cau_hoi = (cau_hoi or "").lower()
    for c in ",.!?":
        cau_hoi = cau_hoi.replace(c, "")
    tu = cau_hoi.split()
    tu_khoa = [t for t in tu if t not in STOP_WORDS]
    return " ".join(tu_khoa).strip()
