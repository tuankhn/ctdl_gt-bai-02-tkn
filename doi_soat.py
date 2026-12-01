"""Nghiệp vụ đối soát giao dịch cuối ngày giữa hệ thống cổng thanh toán VNPAY và sao kê ngân hàng.

Mỗi giao dịch là một list: [mã giao dịch, số tiền (đồng)]. Trong mỗi sổ, mã không trùng nhau;
thứ tự trong sổ là thứ tự ghi nhận, không xếp theo mã.
"""
import timeit

SAMPLE_SYSTEM = [["VP1001", 150000], ["VP1002", 2300000], ["VP1003", 89000], ["VP1005", 560000], ["VP1006", 1200000]]
SAMPLE_BANK = [["VP1006", 1200000], ["VP1001", 150000], ["VP1003", 98000], ["VP1004", 45000], ["VP1002", 2300000]]


def make_books():
    """Có sẵn. Trả về (bản sao sổ hệ thống, bản sao sao kê ngân hàng)."""
    return [tx[:] for tx in SAMPLE_SYSTEM], [tx[:] for tx in SAMPLE_BANK]


def make_big_books(n):
    """Có sẵn. Hai sổ giả lập khoảng n giao dịch, có vài giao dịch thiếu và lệch tiền, thứ tự xáo trộn."""
    system = [[f"VP{(k * 7919) % (n + 17):07d}", 10000 + k] for k in range(n)]
    bank = [[code, amount + (1 if k % 97 == 0 else 0)] for k, (code, amount) in enumerate(system) if k % 50]
    bank.reverse()
    return system, bank


def money(amount):
    """Có sẵn. 2300000 -> "2.300.000đ"."""
    return f"{amount:,}".replace(",", ".") + "đ"


def add_tx(book, code_text, amount_text):
    """Thêm giao dịch vào cuối sổ, trả về giao dịch. Lỗi (sổ giữ nguyên):
    "Mã giao dịch phải gồm VP và 4 chữ số trở lên", "Mã <MÃ> đã có trong sổ", "Số tiền phải là số nguyên dương"."""
    ma = str(code_text).strip().upper()
    phan_so = ma[2:] if ma.startswith("VP") else ""
    if not ma.startswith("VP") or not phan_so.isdigit() or len(phan_so) < 4:
        raise ValueError("Mã giao dịch phải gồm VP và 4 chữ số trở lên")
    for code, _ in book:
        if code == ma:
            raise ValueError(f"Mã {ma} đã có trong sổ")
    try:
        so_tien_float = float(amount_text)
    except (TypeError, ValueError):
        raise ValueError("Số tiền phải là số nguyên dương")
    so_tien = int(so_tien_float)
    if so_tien != so_tien_float or so_tien <= 0:
        raise ValueError("Số tiền phải là số nguyên dương")
    giao_dich = [ma, so_tien]
    book.append(giao_dich)
    return giao_dich


def summary(book):
    """(số giao dịch, tổng tiền)."""
    return len(book), sum(so_tien for _, so_tien in book)


def reconcile_v1(system, bank):
    """Giải pháp 1. Trả về bộ (mã chỉ có ở hệ thống, mã chỉ có ở ngân hàng, list bộ (mã, tiền hệ thống, tiền ngân hàng)
    của các giao dịch lệch tiền); ba list đều xếp tăng dần theo mã; không làm đổi system, bank.

    Cách làm: với mỗi giao dịch của sổ này, dò tuần tự (linear search) trong sổ kia để tìm mã
    trùng. Tốn O(n * m) lần so sánh."""
    chi_he_thong = []
    chi_ngan_hang = []
    lech_tien = []
    for ma, tien_he_thong in system:
        tien_ngan_hang_tim_thay = None
        for ma_bank, tien_bank in bank:
            if ma_bank == ma:
                tien_ngan_hang_tim_thay = tien_bank
                break
        if tien_ngan_hang_tim_thay is None:
            chi_he_thong.append(ma)
        elif tien_ngan_hang_tim_thay != tien_he_thong:
            lech_tien.append((ma, tien_he_thong, tien_ngan_hang_tim_thay))
    for ma, _ in bank:
        co_trong_he_thong = False
        for ma_system, _ in system:
            if ma_system == ma:
                co_trong_he_thong = True
                break
        if not co_trong_he_thong:
            chi_ngan_hang.append(ma)
    chi_he_thong.sort()
    chi_ngan_hang.sort()
    lech_tien.sort(key=lambda bo: bo[0])
    return chi_he_thong, chi_ngan_hang, lech_tien


def reconcile_v2(system, bank):
    """Giải pháp 2: cùng đầu ra với reconcile_v1, cách làm khác và nhanh hơn rõ rệt khi sổ lớn.

    Cách làm: sắp xếp riêng hai bản sao theo mã (O(n log n)), rồi quét song song hai con trỏ (two-pointer
    merge) mỗi bên một lượt O(n + m), không cần dò tuần tự toàn bộ sổ kia cho từng giao dịch."""
    he_thong_sap_xep = sorted(system, key=lambda tx: tx[0])
    ngan_hang_sap_xep = sorted(bank, key=lambda tx: tx[0])
    chi_he_thong = []
    chi_ngan_hang = []
    lech_tien = []
    i = j = 0
    while i < len(he_thong_sap_xep) and j < len(ngan_hang_sap_xep):
        ma_he_thong, tien_he_thong = he_thong_sap_xep[i]
        ma_ngan_hang, tien_ngan_hang = ngan_hang_sap_xep[j]
        if ma_he_thong == ma_ngan_hang:
            if tien_he_thong != tien_ngan_hang:
                lech_tien.append((ma_he_thong, tien_he_thong, tien_ngan_hang))
            i += 1
            j += 1
        elif ma_he_thong < ma_ngan_hang:
            chi_he_thong.append(ma_he_thong)
            i += 1
        else:
            chi_ngan_hang.append(ma_ngan_hang)
            j += 1
    while i < len(he_thong_sap_xep):
        chi_he_thong.append(he_thong_sap_xep[i][0])
        i += 1
    while j < len(ngan_hang_sap_xep):
        chi_ngan_hang.append(ngan_hang_sap_xep[j][0])
        j += 1
    return chi_he_thong, chi_ngan_hang, lech_tien


def benchmark(sizes, number=1):
    """Với từng n trong sizes, trên make_big_books(n): đo bằng timeit thời gian một lần reconcile_v1 và reconcile_v2 (ms).
    Trả về list bộ (n, ms giải pháp 1, ms giải pháp 2)."""
    ket_qua = []
    for n in sizes:
        system, bank = make_big_books(n)
        thoi_gian_1 = timeit.timeit(lambda: reconcile_v1(system, bank), number=number) / number * 1000
        thoi_gian_2 = timeit.timeit(lambda: reconcile_v2(system, bank), number=number) / number * 1000
        ket_qua.append((n, thoi_gian_1, thoi_gian_2))
    return ket_qua
