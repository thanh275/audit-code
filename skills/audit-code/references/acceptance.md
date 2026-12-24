# Bằng chứng và nghiệm thu
review.json chỉ chứa văn bản đã duyệt. Không dán nhật ký, tệp nguồn, handle hay giá trị bí mật. Lưu bằng chứng tối thiểu đã lọc vào evidence. Không dùng tên nhạy cảm trong câu lệnh. Không gửi báo cáo ra ngoài. Kiểm tra cả đầu vào lẫn đầu ra trước khi chia sẻ.
- summary, limits và next là câu tóm tắt, giới hạn, hành động tiếp theo.
- checks giữ 24 dòng theo thứ tự. Mỗi dòng gồm mã, tên có sẵn, trạng thái, bằng chứng. PASS cần kết quả thật đúng phạm vi. FAIL là sai đã xác nhận, PARTIAL chỉ một phần, BLOCKED thiếu điều kiện, NOT_RUN chưa chạy, NOT_FOUND chưa tìm thấy, N/A không áp dụng, UNVERIFIED thiếu căn cứ. Không dùng PASS khi chỉ thấy lệnh hoặc công cụ.
- findings gồm mã, mức P0 mất dữ liệu hoặc không chạy được đến P4 cải tiến, vấn đề, bằng chứng file và dòng, tác động, đề xuất.
- features gồm chức năng, căn cứ, mã và kiểm thử, trạng thái, giới hạn. coverage gồm phạm vi, tổng, đã kiểm, còn lại, cách đo. Số là số nguyên không âm. Tách độ phủ file, đọc tĩnh, rà soát thủ công, runtime và yêu cầu.
- cleanup gồm nhóm, đường dẫn, size, modified y như maps/before.json hoặc mốc hiện tại, lý do và điều kiện. plan gồm ưu tiên, phạm vi, cách làm, nghiệm thu và quay lại. Để plan trống cho 1A.
- tests gồm tên phép kiểm, môi trường cùng lệnh đã rút gọn, mã thoát hoặc N/A, kết quả, giới hạn.
- Chạy render rồi validate với --run và kiểm tra số liệu, CSV, HTML, link, trạng thái cùng các kết luận thủ công. validate kiểm tra tái tạo đầu ra, không quyết định nghiệp vụ. resume mã 3 nghĩa là có thay đổi cần đối chiếu. Metadata không phải hash. Nêu rõ file bị bỏ qua, lỗi, công cụ chưa chạy và phạm vi mẫu.
