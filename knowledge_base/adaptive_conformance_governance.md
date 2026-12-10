# Quản trị Tính nhất quán Kiến trúc & Mã nguồn trong Hệ thống Adaptive Multi-Agent

Trong hệ thống Adaptive Multi-Agent (5 tác nhân điều phối qua LangGraph và vòng lặp thích nghi MAPE-K), Coordinator Agent chịu trách nhiệm tổng hợp findings, delta giữa các vòng lặp và đánh giá độ tin cậy.

Module RAG của Reporting Agent chỉ thực hiện truy xuất tri thức kiến trúc chuẩn từ Kho tri thức (knowledge_base) để bổ sung ngữ cảnh diễn giải và dẫn chiếu tài liệu, tuyệt đối không làm thay đổi các số liệu thống kê gốc (số lượng violation, review, compliant, tỷ lệ bao phủ recommendation hoặc điểm tin cậy) do Coordinator cung cấp.
