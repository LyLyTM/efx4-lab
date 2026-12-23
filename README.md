# efx4-lab

Phòng thí nghiệm nhỏ kiểm chứng **phân bổ EFX cho bốn agent định giá
cộng tính**: census chính xác mọi phân bổ, EFX chỉ giữa các agent kề
nhau trên chu trình, so với EF1/không ghen tị, heuristic draft và tìm
kiếm cục bộ, branch-and-bound tìm phân bổ EFX, giá phúc lợi của tính
công bằng, và săn instance khó.

Nguồn cảm hứng: Yaqiao Li, *EFX exists for four agents along a cycle
or at most ten goods* (arXiv:2612.36871, nộp 22/12/2026). Lab **chỉ
đọc abstract**; định nghĩa dùng ở đây là định nghĩa chuẩn, ghi tường
minh: phân bổ đầy đủ (mỗi món cho đúng một agent) là *EFX* nếu với
mọi cặp `i ≠ j` và mọi món `g` trong bó của `j`,
`v_i(A_i) ≥ v_i(A_j \ {g})`, tương đương
`v_i(A_i) ≥ v_i(A_j) − min_{g∈A_j} v_i(g)` khi `A_j` khác rỗng.
*Cycle-EFX* chỉ yêu cầu điều kiện cho các cặp kề nhau trên chu trình
`0-1-2-3-0` (cả hai chiều). EF1 thay `min` bằng `max`; không ghen tị
bỏ hẳn phép loại món. Lab không tái lập chứng minh (một phần có hỗ
trợ máy tính) của tác giả và không dùng file ancillary của bài báo.
Thư viện chuẩn Python thuần, không phụ thuộc ngoài.

## Chạy

```bash
python3 -m unittest discover -s tests   # 24 test, ~11 giây
python3 -m benchmarks.bench             # 8 bảng số liệu, ~100 giây
```

## Phát hiện chính (số liệu từ benchmark, seed cố định)

- **EFX tồn tại ở mọi nơi đã kiểm, nhưng phân bổ EFX rất hiếm**:
  định giá 0..9, tỉ lệ phân bổ EFX trong census giảm từ 9,42%
  (m=4 món) xuống 1,03% (m=6), 0,74% (m=8), 0,36% (m=9); cycle-EFX
  gấp khoảng 2–3 lần, EF1 gấp 10–20 lần, không ghen tị chỉ
  0,03–0,07% (và không tồn tại ở 33/40 instance m=4 nhưng tồn tại ở
  20/20 instance m=8 trong mẫu). Kiểm chứng toàn bộ: mọi profile
  định giá giống hệt nhau với giá trị {0,1,2}, m=7 (2.187 profile)
  và mọi đa tập 6 món theo type nhị phân (54.264 profile, type =
  tập agent coi món có giá trị 1) đều có EFX, quyết định chính xác
  bằng B&B từng profile. Ngoài phạm vi ≤10 món của abstract, B&B
  vẫn tìm thấy EFX ở 100/100 instance ngẫu nhiên m=11.
- **Chế độ định giá quyết định độ khó**: ở m=8, số phân bổ EFX trung
  bình (trên 65.536) từ 8.888 (thưa 90% số 0) và 2.031 (nhị phân)
  xuống 612 (giống hệt nhau), 488 (tương quan) và 399 (0..99).
  Độ chùng tốt nhất (best slack) chạm 0 ở các chế độ nhị phân/giống
  hệt/thưa — instance chặt tồn tại — nhưng trung bình 4,9 ở thang
  0..9. Giá phúc lợi của EFX bằng 0 trong mẫu ở chế độ nhị phân,
  0..3 và giống hệt (tỉ số phúc lợi EFX tốt nhất/tối đa = 1,0000),
  nhưng xuống tới 0,875 ở chế độ thưa và 0,905 ở chế độ tương quan.
- **Nới lỏng chu trình mua được khoảng gấp đôi phân bổ, và chỗ ngồi
  quan trọng**: số cycle-EFX gấp trung bình 2,05 lần số EFX đầy đủ
  (m=8), 48,1% phân bổ cycle-EFX không phải EFX đầy đủ, và ghen tị
  chéo (cặp đối diện) bên trong phân bổ cycle-EFX đạt trung bình
  tối đa 15,1 — lớn so với thang giá trị 0..9. Ba cách xếp chỗ ngồi
  phân biệt của 4 agent cho số cycle-EFX lệch nhau hệ số trung bình
  1,42 (tối đa 1,74, m=7); EFX cho cả ba cách xếp chỗ tương đương
  đúng EFX đầy đủ, vì mọi cặp đều kề nhau trong một cách xếp nào đó
  (kiểm chứng bằng test trên mọi phân bổ).
- **Heuristic đơn giản gần như luôn thắng, trừ tham lam phúc lợi**:
  draft rắn (snake) cho EFX ở 59/60, 52/60, 60/60, 60/60 instance
  với m=8, 10, 12, 16; thứ tự draft tốt nhất trong 48 thứ tự
  (24 hoán vị + bản rắn) thắng 60/60 ở mọi m; tìm kiếm cục bộ
  (di chuyển/hoán đổi, giảm tổng thâm hụt EFX) sửa được mọi điểm
  xuất phát trong mẫu, kể cả ngẫu nhiên. Ngược lại phân bổ tối đa
  phúc lợi từng món chỉ là EFX 10–14/60 lần.
- **B&B gần như tức thì trừ khi định giá giống hệt**: nút tìm kiếm
  trung bình 30–59 ở m=10–20 (tối đa 2.052 ở một instance m=14),
  nhưng 734 nút trung bình, tối đa 5.310, ở chế độ giống hệt nhau
  m=12 — đối xứng giữa các agent là nguồn khó chính cho tìm kiếm,
  không phải số món. Cận cắt tỉa dùng tính đơn điệu: vế phải
  `v_i(A_j) − min v_i` không bao giờ giảm khi `A_j` lớn lên.
- **Nash gần như là EFX, phúc lợi thì không**: ở m=7, mọi phân bổ
  tối đa phúc lợi Nash đều là EFX ở 19/20 instance (và luôn là EF1,
  đúng lý thuyết cổ điển), trong khi phân bổ tối đa phúc lợi
  utilitarian là EFX chỉ ở 5/20. Tỉ số phúc lợi của EFX tốt nhất so
  với không ràng buộc: tối thiểu 0,923, trung bình 0,980.
- **Instance khó nhất săn được vẫn còn xa phản ví dụ**: hill-climb
  theo số phân bổ EFX (census chính xác mỗi bước) ở m=7 hạ xuống
  còn 43/16.384 phân bổ EFX (0,26%) với best slack 3 và 202 phân bổ
  cycle-EFX — gấp 4,7 lần EFX đầy đủ. Ngẫu nhiên m=8 tối thiểu
  203/65.536 trong 30 instance.
- **Món giá trị 0 không vô hại, và "chores" theo định nghĩa goods là
  tầm thường**: thêm một món mọi người đều coi giá trị 0 vào
  instance dương m=7 chỉ nhân số phân bổ EFX với ~1,58 thay vì 4 —
  chỉ 39,5% cách đặt món 0 vào một phân bổ EFX giữ được EFX, vì món
  0 trong bó của `j` ép `v_i(A_i) ≥ v_i(A_j)` (loại món 0 không đổi
  gì). Ngược lại, nếu mọi giá trị đều âm, cho tất cả cho một agent
  luôn là EFX theo định nghĩa goods (loại món âm nhất để lại phần
  còn lại không dương) — giả thiết món hàng không âm là chịu lực
  theo chiều ngược lại với trực giác. Định giá trộn dấu −5..9, m=7
  vẫn luôn có EFX trong mẫu (tối thiểu 20 phân bổ).

## Cấu trúc

- `efx4/core.py` — định nghĩa EFX/cycle-EFX/EF1/không ghen tị, độ
  chùng theo cặp, census chính xác bằng bảng tập con, B&B tìm EFX
  với cận đơn điệu, draft/rắn, tham lam phúc lợi, tìm kiếm cục bộ,
  phân bổ cực trị phúc lợi/Nash, sinh instance các chế độ,
  hill-climb săn instance khó.
- `tests/test_efx4.py` — 24 test: oracle độc lập đối chiếu census,
  khoảng cách EFX/EF1, ba cách xếp chỗ, món 0, chores, bất biến
  thang/hoán vị, B&B m=10–12, kiểm chứng toàn bộ profile giống hệt
  {0,1,2} m=6 và đa tập type nhị phân m=5.
- `benchmarks/bench.py` — 8 bảng số liệu ở trên.

## English summary

Exact laboratory for EFX allocations with four additive agents
(inspired by arXiv:2612.36871, abstract only; standard definitions
stated explicitly, author's proof not reproduced). EFX allocations
are rare — 9.42% of all allocations at m=4 goods down to 0.36% at
m=9 for values 0..9, with cycle-EFX about 2–3x as common and EF1
10–20x — yet existence held in every check: exhaustive identical
profiles over {0,1,2} at m=7 (2,187 profiles), all binary
type-multisets at m=6 (54,264 profiles), and 100/100 random m=11
instances beyond the abstract's ten-goods range. The cycle
relaxation buys about 2.05x as many allocations, 48.1% of them not
fully EFX with large diagonal envy; seating choice changes the
cycle-EFX count by a factor 1.42 on average, and EFX for all three
seatings is exactly full EFX. Snake draft and local search almost
always succeed while welfare-greedy succeeds ~20% of the time;
branch-and-bound is near-instant except under identical valuations
(agent symmetry is the hard case). Max-Nash allocations were EFX in
19/20 instances (always EF1), max-welfare only 5/20; the welfare
price of EFX averaged 0.980. A universally zero-valued good is not
innocuous (only 39.5% of placements into an EFX allocation stay
EFX), while all-chores instances are trivially EFX under the goods
definition. Pure standard library; 24 tests, 8 benchmark tables.
