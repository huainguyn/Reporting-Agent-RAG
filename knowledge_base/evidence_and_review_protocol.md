# Quy trình Xác minh Bằng chứng và Findings trạng thái REVIEW

Đối với các finding ở trạng thái REVIEW (chưa đủ cơ sở kết luận vi phạm hay tuân thủ) hoặc thiếu bằng chứng mã nguồn (evidence), nhóm phát triển cần đối chiếu phạm vi biên kiến trúc (bounded context) và danh mục module kế thừa (legacy modules).

Mọi module nằm ngoài đặc tả kiến trúc hiện hành cần được xác nhận chủ sở hữu, rà soát luồng gọi thực tế và cập nhật vào tài liệu kiến trúc mục tiêu trước khi phân loại lại trạng thái tuân thủ.
