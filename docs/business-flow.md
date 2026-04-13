# Luồng Nghiệp Vụ - Nền tảng Startup Pitch Booking

Document này mô tả chi tiết quá trình tương tác của người dùng trên nền tảng kết nối Startup và Nhà đầu tư (Investor). Luồng nghiệp vụ tập trung vào việc tạo cơ hội trình bày (pitching) và theo dõi quá trình này từ đầu đến cuối.

---

## 1. Các Vai Trò (Actors)

Hệ thống cung cấp dịch vụ cho 3 nhóm người dùng chính:
1. **Startup (Người sáng lập - Founder):** Các công ty khởi nghiệp có nhu cầu huy động vốn, tìm kiếm cố vấn, và muốn đặt lịch trình bày ý tưởng (pitch) với nhà đầu tư.
2. **Nhà đầu tư (Investor):** Các cá nhân, quỹ đầu tư thiên thần, quỹ mạo hiểm muốn tìm kiếm các startup tiềm năng và sắp xếp các buổi nghe thuyết trình.
3. **Quản trị viên (Admin):** Người điều hành nền tảng, quản lý người dùng, duyệt hồ sơ startup để đảm bảo chất lượng.

---

## 2. Luồng Nghiệp Vụ Cốt Lõi (End-to-End Business Flow)

Quá trình từ lúc có ý tưởng đến lúc kết thúc buổi pitching trải qua 5 giai đoạn chính:

### Giai đoạn 1: Gia nhập và Chuẩn bị Hồ Sơ
1. **Đăng ký / Đăng nhập:** Hệ thống xử lý đăng ký tài khoản mới và cấp quyền dựa trên loại người dùng (Startup hoặc Investor).
2. **Investor đăng ký khung giờ (Availability):** Các nhà đầu tư truy cập hệ thống để công bố các khoảng thời gian họ rảnh trong tuần/tháng (ví dụ: Thứ 3 hàng tuần từ 9h-11h). Hệ thống sẽ chia nhỏ lịch này thành các "Khung giờ trống" (Pitch Slots) sẵn sàng cho việc đặt lịch.

### Giai đoạn 2: Nộp Đơn Xin Pitching (Pitch Request)
1. **Startup nộp đơn:** Founder của Startup chọn một Nhà đầu tư/Chương trình và nộp đơn xin pitching. Đơn này bao gồm thông tin chi tiết về ý tưởng, sản phẩm, và file tài liệu thuyết trình (Pitch Deck).
2. **Hệ thống ghi nhận:** Đơn được đưa vào trạng thái **"Chờ Duyệt - REGISTERED"**.
3. **Kiểm duyệt (Review):** Admin hệ thống hoặc chính Nhà đầu tư sẽ đọc hồ sơ. Dựa vào chất lượng của Pitch Deck, họ quyết định **"Chấp nhận - APPROVED"** hoặc **"Từ chối - REJECTED"**.

### Giai đoạn 3: Đặt Lịch & Chốt Thời Gian (Scheduling)
Ngay khi đơn xin pitching được chuyển sang trạng thái APPROVED, Startup được cấp quyền đặt lịch:
1. **Chọn khung giờ:** Startup sẽ nhìn thấy danh sách các Khung giờ trống (Pitch Slots) của Nhà đầu tư. Startup chỉ định một khung giờ phù hợp nhất.
2. **Chặn trùng lịch (Anti-Double Booking):** Hệ thống lập tức "giữ chỗ" để đảm bảo không có Startup thứ 2 nào có thể đặt vào chung khung giờ này.
3. **Tạo Phòng Họp Trực Tuyến:** Sau khi "giữ chỗ" thành công, hệ thống tự động sinh ra một phòng họp trực tuyến (VD: Zoom Meeting URL) theo đúng lịch trình đó.
4. **Xác nhận (Confirmation):** Thời gian và phòng họp được chốt (CONFIRMED). Toàn bộ lời mời, đường link cuộc họp, tài liệu sẽ được thông báo đến email của cả Founder và Investor.

*(Lưu ý: Nếu trong quá trình hệ thống đang giữ chỗ mà phát sinh lỗi hoặc khung giờ bị nhà đầu tư hủy đột xuất, hệ thống sẽ tự động hoàn tác và báo lỗi cho Startup chọn giờ khác).*

### Giai đoạn 4: Diễn ra Buổi Pitching
1. **Tham gia họp:** Startup và Investor sử dụng link họp trực tuyến được cung cấp để tham gia.
2. **Cập nhật trạng thái:** Sau khi thời gian họp kết thúc, buổi pitching được đánh dấu là "Đã hoàn thành".

### Giai đoạn 5: Hậu Pitching (Phản hồi & Cấp Vốn)
Sau khi hai bên gặp mặt, có 3 quy trình vệ tinh diễn ra:
1. **Phản hồi (Feedback):** Nhà đầu tư để lại nhận xét, chấm điểm và góp ý chi tiết cho Startup về ý tưởng, tiềm năng thị trường, khả năng thực thi.
2. **Kết nối Nguồn lực (Resource & Matchmaking):** Dựa vào đánh giá, nền tảng có thể gợi ý thêm các khóa huấn luyện (Resource đồ án môn) hoặc kết nối Startup với các Partner khác phù hợp hơn.
3. **Đầu tư (Funding):** Nếu Investor quyết định mở hầu bao, một hồ sơ Funding Request sẽ được tạo và lưu trữ trên hệ thống để bắt đầu quá trình thẩm định sâu hơn (Due Diligence).

---

## 3. Các Xử Lý Phụ Trợ (Alternative Flows)

*   **Hủy lịch hẹn tự nguyện:** Nếu vì lý do bất khả kháng, Startup hoặc Investor chủ động Hủy (Cancel) lịch hẹn, hệ thống sẽ giải phóng khung giờ đó thành "Trống" trở lại để người khác có cơ hội đặt, đồng thời gửi thông báo xin lỗi/cập nhật đến đối tác.
*   **Danh sách chờ (Waitlist):** Nếu Investor đã kín toàn bộ lịch, Startup được duyệt có thể đăng ký vào danh sách chờ. Khi có Startup khác hủy lịch, người trong Waitlist sẽ được thông báo ngay lập tức.
