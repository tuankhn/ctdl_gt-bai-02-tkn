# Phân tích và thiết kế: đối soát VNPAY

## 1. Input / Output

| Chức năng | Dữ liệu nhập (kiểu) | Kết quả in ra khi hợp lệ | Thông báo trong các bẫy |
|---|---|---|---|
| 1. Xem tóm tắt hai sổ | không nhập thêm | `Hệ thống: <n> giao dịch, tổng <tiền>đ` và `Ngân hàng: <n> giao dịch, tổng <tiền>đ` | sổ rỗng: `0 giao dịch, tổng 0đ` |
| 2. Thêm giao dịch | chọn sổ `1`/`2`, rồi `mã` (chuỗi), `số tiền` (chuỗi) | `Đã thêm <mã> <tiền>đ. Sổ có <n> giao dịch.` | chọn sổ sai: `Lựa chọn không hợp lệ.`; mã sai dạng: `Lỗi: Mã giao dịch phải gồm VP và 4 chữ số trở lên`; mã trùng: `Lỗi: Mã <MÃ> đã có trong sổ`; số tiền không phải số nguyên dương: `Lỗi: Số tiền phải là số nguyên dương` (sổ giữ nguyên trong mọi lỗi) |
| 3. Đối soát | chọn giải pháp `1`/`2` | 3 dòng: `Chỉ có ở hệ thống: ...`, `Chỉ có ở ngân hàng: ...`, `Lệch số tiền: ...`, mã xếp tăng dần | chọn giải pháp sai: `Lựa chọn không hợp lệ.`; nhóm rỗng in `(không có)`; hai sổ không bị thay đổi sau khi đối soát |
| 4. Đo so sánh hai giải pháp | không nhập thêm | bảng `n \| giải pháp 1 (ms) \| giải pháp 2 (ms)` với n = 1.000/2.000/4.000, có hệ số `(x...)` từ dòng thứ hai | không có bẫy riêng |
| 5. Thoát | không nhập thêm | `Đã lưu biên bản đối soát. Tạm biệt!` rồi dừng | — |
| Menu phụ sai | lựa chọn khác 1/2 | — | `Lựa chọn không hợp lệ.` |
| Menu chính sai | lựa chọn khác 1-5 | — | `Lựa chọn không hợp lệ, vui lòng nhập số từ 1 đến 5.` |

## 2. Luồng chương trình

```
system, bank = make_books()
lặp mãi:
    in menu chính
    đọc lựa_chọn
    nếu lựa_chọn == "1": in tóm tắt summary(system), summary(bank)
    elif lựa_chọn == "2": add_menu(system, bank)      # chọn sổ, đọc mã + số tiền, gọi add_tx, bắt ValueError
    elif lựa_chọn == "3": reconcile_menu(system, bank) # chọn giải pháp, gọi reconcile_v1/v2, in print_result
    elif lựa_chọn == "4": benchmark_menu()             # gọi benchmark(SIZES), in bảng
    elif lựa_chọn == "5": in "Đã lưu biên bản đối soát. Tạm biệt!"; dừng
    else: in "Lựa chọn không hợp lệ, vui lòng nhập số từ 1 đến 5."
```

Mọi hàm trong `doi_soat.py` thuần túy (không `input()`/`print()`, không `dict`/`set`/`collections`), chỉ dùng `list` và `sorted()`. `reconcile_v1`/`reconcile_v2` luôn làm việc trên dữ liệu đọc ra, không `append`/`remove`/sắp xếp tại chỗ (in-place) hai sổ gốc — `reconcile_v2` dùng `sorted(...)` tạo **bản sao mới** đã sắp xếp, không đụng tới `system`/`bank` truyền vào.

## 3. Hai giải pháp đối soát

### Giải pháp 1 — dò tuần tự (linear search) từng cặp sổ

Ý tưởng: với mỗi giao dịch trong sổ này, duyệt toàn bộ sổ kia để tìm mã trùng (giống cách đối chiếu bằng mắt từng dòng).

Minh họa trên dữ liệu mẫu — với `VP1003` (hệ thống 89.000đ): duyệt qua `bank` lần lượt `VP1006, VP1001, VP1003` → gặp `VP1003` ở vị trí thứ 3, so tiền `89.000 != 98.000` → ghi nhận lệch. Với `VP1005`: duyệt hết 5 dòng `bank` không tìm thấy → "chỉ có ở hệ thống". Tương tự duyệt `bank` tìm trong `system` để ra `VP1004` chỉ có ở ngân hàng.

Mã giả:
```
cho mỗi (mã, tiền_hệ_thống) trong system:
    tìm (mã, tiền_ngân_hàng) tương ứng trong bank bằng vòng lặp duyệt hết bank
    nếu không tìm thấy: thêm mã vào "chỉ có ở hệ thống"
    ngược lại nếu tiền khác nhau: thêm vào "lệch tiền"
cho mỗi (mã, _) trong bank:
    tìm mã đó trong system bằng vòng lặp duyệt hết system
    nếu không tìm thấy: thêm mã vào "chỉ có ở ngân hàng"
sắp xếp ba list theo mã tăng dần
```

### Giải pháp 2 — sắp xếp rồi quét song song hai con trỏ (merge, kiểu "trộn" của merge sort)

Ý tưởng: sắp xếp **bản sao** hai sổ theo mã, rồi dùng hai con trỏ `i`, `j` cùng tiến từ đầu; so hai mã ở vị trí hiện tại — bằng nhau thì so tiền, mã nào nhỏ hơn thì thuộc "chỉ có ở sổ đó" và chỉ tiến con trỏ của sổ đó. Chỉ cần một lượt quét duy nhất sau khi đã sắp xếp vì mã trong mỗi sổ không trùng nhau.

Minh họa trên dữ liệu mẫu: sau khi sắp xếp, `system` = `VP1001, VP1002, VP1003, VP1005, VP1006`; `bank` = `VP1001, VP1002, VP1003, VP1004, VP1006`. Quét song song: `VP1001`=`VP1001` khớp tiền; `VP1002`=`VP1002` khớp tiền; `VP1003`=`VP1003` nhưng tiền khác (89.000 ≠ 98.000) → lệch; tiếp `system` có `VP1005` < `bank` có `VP1004`? so sánh chuỗi `"VP1004" < "VP1005"` nên trước hết `bank` nhỏ hơn → `VP1004` vào "chỉ có ở ngân hàng", tiến con trỏ bank tới `VP1006`; so `VP1005` (system) < `VP1006` (bank) → `VP1005` vào "chỉ có ở hệ thống"; cuối cùng `VP1006`=`VP1006` khớp tiền. Kết quả giống hệt giải pháp 1 nhưng không cần dò lặp lồng nhau.

Mã giả:
```
hệ_thống_sx = sắp xếp bản sao system theo mã
ngân_hàng_sx = sắp xếp bản sao bank theo mã
i = j = 0
trong khi i < len(hệ_thống_sx) và j < len(ngân_hàng_sx):
    nếu mã bằng nhau:
        so tiền, khác thì ghi lệch; tiến cả i và j
    nếu mã hệ_thống < mã ngân_hàng: ghi "chỉ có ở hệ thống"; tiến i
    ngược lại: ghi "chỉ có ở ngân hàng"; tiến j
phần còn thừa của mỗi sổ (nếu có) thuộc nhóm "chỉ có ở" sổ đó
```

## 4. So sánh

| Tiêu chí | Giải pháp 1 (dò tuần tự) | Giải pháp 2 (sắp xếp + hai con trỏ) |
|---|---|---|
| Tốc độ (Big-O) | O(n·m) — với n ≈ m thì O(n²) | O(n log n + m log m) nhờ sắp xếp, phần quét chỉ O(n + m) |
| Số đo thực tế (ms, máy đo) | 1.000: 14.6 — 2.000: 46.5 (x3.2) — 4.000: 175.0 (x3.8) | 1.000: 0.3 — 2.000: 0.5 (x1.7) — 4.000: 1.0 (x2.0) |
| Bộ nhớ phụ | O(1) ngoài 3 list kết quả, không tạo bản sao sổ | O(n + m) do phải tạo hai bản sao đã sắp xếp (`sorted()` trả về list mới) |
| Độ dễ đọc | Rất trực quan, giống cách đối chiếu thủ công, dễ hiểu với người mới | Cần hiểu kỹ thuật "hai con trỏ" trên dữ liệu đã sắp xếp, khó hình dung hơn lúc đầu |
| Dễ bảo trì | Dễ sửa, dễ thêm điều kiện so khớp mới vì logic tuyến tính, không có bất biến phức tạp | Phải giữ đúng bất biến "cả hai sổ đều đã sắp xếp" khi sửa, rủi ro cao hơn nếu thêm logic mới |
| Phù hợp ngày sale (n lớn) | Không phù hợp — thời gian tăng theo bình phương n, hơn 100.000 giao dịch sẽ treo | Phù hợp — thời gian tăng gần tuyến tính (n log n), dưới 2 giây với 100.000 giao dịch |

Phiên bản Python: 3.x, máy đo: container Linux x86_64 dùng để chạy bài kiểm tra.

| n | Giải pháp 1 (ms) | Giải pháp 2 (ms) |
|---|---|---|
| 1.000 | 14.6 | 0.3 |
| 2.000 | 46.5 (x3.2) | 0.5 (x1.7) |
| 4.000 | 175.0 (x3.8) | 1.0 (x2.0) |

Lựa chọn và lý do: chọn **giải pháp 2** cho ngày sale. Hệ số tăng của giải pháp 1 tiến gần x4 mỗi khi n gấp đôi — đúng với O(n²) — nên với hơn 100.000 giao dịch thời gian sẽ lên tới hàng chục giây, vượt quá "2 giây" yêu cầu và làm trễ giờ chốt sổ. Giải pháp 2 có hệ số tăng chỉ khoảng x1.7–2.0 (gần tuyến tính, đúng O(n log n)), đáp ứng tốt yêu cầu hiệu năng dù phải trả thêm một chút bộ nhớ phụ để lưu hai bản sao đã sắp xếp — đánh đổi hợp lý khi dữ liệu lớn. Giải pháp 1 vẫn hữu ích để đối chiếu/kiểm tra tính đúng đắn khi sổ nhỏ (vài nghìn giao dịch) vì code đơn giản, ít khả năng sai.
