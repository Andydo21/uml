# Tài liệu Mô tả Luồng Nghiệp Vụ - Startup Pitch Booking

Tài liệu này mô tả chi tiết bằng văn bản về luồng nghiệp vụ "Đặt lịch Pitching" (Startup Pitch Booking) xuyên suốt các microservices trong hệ thống. Luồng được thiết kế dựa trên pattern **Choreography Saga**, kết hợp **Transactional Outbox**, **Idempotency** và **Circuit Breaker** để đảm bảo tính nhất quán (Consistency) và chống chịu lỗi (Resilience).

---

## 1. Các thành phần tham gia (Actors & Services)

*   **Người dùng (Roles):**
    *   **Startup (Founder):** Người gửi yêu cầu pitching và đặt lịch.
    *   **Investor:** Người mở các khung giờ trống (Pitch Slot) để Startup đặt lịch.
*   **Microservices tham gia:**
    *   **Booking Service:** Khởi tạo yêu cầu đặt lịch, là nơi bắt đầu Saga và ghi nhận kết quả cuối cùng.
    *   **Scheduling Service:** Quản lý lịch trống của Investor, xử lý khóa (lock) slot chống double-booking.
    *   **Meeting Service:** Tự động tạo link họp trực tuyến (Zoom/Meet) sau khi lịch được chốt.

---

## 2. Chi tiết luồng nghiệp vụ (Step-by-Step)

### Bước 1: Chuẩn bị & Nhập liệu
Trước khi luồng đặt phòng thực sự diễn ra, các tiền đề sau phải được thỏa mãn:
1.  **Investor tạo lịch trống:** Thông qua Scheduling Service, Investor tạo một `PitchSlot` với trạng thái là `AVAILABLE`.
2.  **Startup nộp đơn & được duyệt:** Thông qua Booking Service, Startup nộp đơn xin pitch (`PitchRequest`). Admin hoặc Investor sẽ duyệt đơn này (`APPROVED`).

### Bước 2: Bắt đầu Đặt lịch (Saga Initiation - Booking Service)
Khi Startup chọn một phương án thời gian và nhấn "Đặt lịch":
1.  **Gửi Request:** Client gửi request đặt lịch đến Booking Service với `Idempotency-Key` ở header để tránh bị double-click tạo ra 2 booking trùng lặp.
2.  **Kiểm tra Idempotency:** Booking Service tra cứu `IdempotencyRecord`. Nếu request đã từng xử lý, nó sẽ trả về kết quả cũ ngay lập tức mà không làm gì thêm.
3.  **Lưu Database & Outbox:** Booking Service tạo một bản ghi `PitchBooking` với trạng thái `INITIALIZED`. Cùng trong một *Database Transaction*, nó lưu một sự kiện `pitch_booking_initiated` vào bảng `OutboxEvent`.
4.  **Bắn Event Kafka:** Outbox Processor (chạy ngầm) đọc bảng Outbox và publish event `pitch_booking_initiated` lên topic Kafka `pitching_events`, sau đó xóa/đánh dấu outbox là đã xử lý.

### Bước 3: Đảm bảo độc quyền (Concurrency Control - Scheduling Service)
Ngay khi có booking mới, Scheduling Service cần khóa (lock) cái slot thời gian đó lại:
1.  **Nhận Event:** Kafka Consumer của Scheduling Service nhận được message `pitch_booking_initiated`.
2.  **Khóa Slot chặn race-condition:** Thực thi lệnh `SELECT FOR UPDATE` trên cơ sở dữ liệu đối với `PitchSlot` đó. Điều này đảm bảo nếu có 2 Startup cùng lúc đặt 1 slot, chỉ 1 người được đi tiếp, người kia sẽ bị block chờ.
3.  **Kiểm tra trạng thái:**
    *   **Trường hợp Thành công (Slot = AVAILABLE):** Cập nhật trạng thái slot thành `BOOKED`. Lưu sự kiện `slot_confirmed` vào Outbox và đẩy lên Kafka.
    *   **Trường hợp Thất bại (Slot đã bị người khác đặt):** Không làm gì với slot, lưu sự kiện `slot_failed` vào Outbox và đẩy lên Kafka.

### Bước 4: Tạo phòng trực tuyến (Auto-Creation - Meeting Service)
Chỉ diễn ra nếu Scheduling Service đã "khóa" slot thành công (nhận event `slot_confirmed`):
1.  **Nhận Event:** Kafka Consumer của Meeting Service nhận message `slot_confirmed`.
2.  **Gọi API lấy giờ (Circuit Breaker):** Meeting Service cần biết "Mấy giờ họp?" nên gọi HTTP GET sang Scheduling Service. Lời gọi này được bảo vệ bởi *Circuit Breaker*. Nếu Scheduling Service bị sập, Circuit Breaker sẽ bật mở, ngắt kết nối và dùng "thời gian dự phòng" (ví dụ: lấy giờ hiện tại + 30 phút) để Consumer Kafka không bị treo.
3.  **Tạo Meeting:** Dựa vào thời gian đã có, Meeting Service lưu một bản ghi `Meeting` (với link Zoom ảo).
4.  **Phản hồi:**
    *   **Thành công:** Lưu event `meeting_auto_created` vào Outbox, sau đó publish lên Kafka.
    *   **Thất bại (Lỗi DB, v.v.):** Lưu event `meeting_failed` vào Outbox, publish lên Kafka.

### Bước 5: Chốt hạ hoặc Hoàn tác (Saga Finalization or Compensation)

Dựa vào các kết quả trả về từ Scheduling và Meeting, hệ thống sẽ đưa ra quyết định cuối cùng:

*   **Nhánh Thành Công (Happy Path):**
    *   Booking Service nhận được event `meeting_auto_created`.
    *   Nó cập nhật trạng thái của `PitchBooking` từ `INITIALIZED` thành `CONFIRMED`. Giao dịch hoàn tất rực rỡ!

*   **Nhánh Thất bại do hết chỗ (Rollback Path 1):**
    *   Booking Service nhận event `slot_failed` từ Scheduling Service.
    *   Nó cập nhật trạng thái `PitchBooking` về `FAILED`. Các bên dừng lại.

*   **Nhánh Thất bại do lỗi Meeting Service (Rollback Path 2):**
    *   Cả Booking Service và Scheduling Service đều nhận event `meeting_failed` từ Kafka.
    *   **Scheduling Service (Compensate):** Chạy lệnh hoàn tác, đổi trạng thái Slot từ `BOOKED` trả ngược lại thành `AVAILABLE` (Release inventory).
    *   **Booking Service:** Cập nhật trạng thái của `PitchBooking` về `FAILED`.

---

## 3. Tổng kết các giải pháp kỹ thuật đã áp dụng trong luồng:

Trong luồng bằng chữ này, bạn có thể thấy 3 vấn đề kỹ thuật lớn đã được giải quyết:
1.  **Idempotency:** 100% các request cập nhật (đặc biệt là tạo Booking) đều an toàn. Dù user spam nút "Submit", mạng bị chập chờn gửi 5 cái request giống hệt nhau, hệ thống chỉ nhận 1 cái, 4 cái kia replay kết quả lấy từ database (Idempotency Records).
2.  **Saga - Transactional Outbox:** Đảm bảo "Viết vào DB xong là chắc chắn bắn Kafka thành công chứ không bị mất tin nhắn giữa chừng". Ghi DB và ghi bảng Outbox trong cùng 1 Transaction nguyên tử (`transaction.atomic()`).
3.  **Choreography Saga:** Booking không nắm quyền ra lệnh. Booking chỉ "loa loa" lên Kafka. Scheduling nghe thấy thì tự làm việc của mình rồi "loa loa" tiếp. Việc này giúp các service cực kỳ độc lập, sập 1 con cũng không kéo sập toàn hệ thống. Mọi lỗi đều có tin nhắn "báo lỗi" (`_failed`) để các bên liên quan tự biết đường rollback (nhả lock slot).
