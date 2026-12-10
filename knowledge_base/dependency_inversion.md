# Nguyên lý Đảo ngược Phụ thuộc (Dependency Inversion & Cyclic Dependencies)

Theo nguyên lý Dependency Inversion Principle (DIP), các module cấp cao không nên phụ thuộc trực tiếp vào module cấp thấp mà cả hai nên phụ thuộc vào abstraction (interface hoặc port).

Khi xuất hiện phụ thuộc vòng (cyclic dependency) hoặc phụ thuộc xuyên tầng, hướng chuẩn hóa kiến trúc là tách hợp đồng giao tiếp (interface/DTO) ra tầng trung gian hoặc tầng nghiệp vụ, sau đó tiêm phụ thuộc (Dependency Injection) tại thời điểm chạy để đảm bảo đồ thị phụ thuộc có hướng không chu trình (DAG).
