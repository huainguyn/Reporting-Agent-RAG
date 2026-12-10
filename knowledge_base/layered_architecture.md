# Quy tắc Kiến trúc Phân tầng (Layered Architecture)

Trong kiến trúc phân tầng chuẩn (Presentation -> Service -> Data), luồng phụ thuộc chỉ được phép đi từ tầng trên xuống tầng liền kề bên dưới.

Tầng Presentation (ví dụ Controller, UI) không được truy cập trực tiếp tầng Data (Repository, DAO, Entity/Database) mà phải giao tiếp thông qua tầng Service (Application/Business Logic). Việc vi phạm quy tắc phân tầng làm tăng độ kết dính (tight coupling), phá vỡ tính đóng gói nghiệp vụ và gây khó khăn khi kiểm thử hoặc thay đổi cơ chế lưu trữ dữ liệu.
