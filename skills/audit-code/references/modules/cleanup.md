# AUD-24 · Phân loại tệp

Dùng kiểm kê và `17_DON_DEP.csv`. Phân loại mã dùng thật, tệp sinh lại được, cache, báo cáo cũ, bản trùng, tài liệu chưa thay thế và phần không rõ. Xem nơi tham chiếu, Git, kích thước, ngày sửa, cách tái tạo, đường dẫn và nhu cầu lưu trữ. Báo cáo, prompt, dữ liệu người dùng và thứ trông cũ không tự trở thành rác.

- 7A liệt kê. 7B thêm lý do, rủi ro và khuyến nghị. 7C cần 1C, kiểm `render` và `validate` rồi đề nghị danh sách tệp cụ thể. Không tự chấp thuận.
- Chỉ di chuyển .DS_Store có chữ ký đúng hoặc .pyc trong __pycache__ có file .py tương ứng. Không di chuyển tệp Git quản lý, kho chưa rõ, liên kết, tệp ngoài phạm vi, PROJECTS, báo cáo hay mã nguồn. Dữ liệu và sản phẩm khác phải giữ lại.
- Gọi `cleanup-plan --run "$RUN" --file .DS_Store` và lặp --file. Đối chiếu đường dẫn, hash, dung lượng với danh sách được duyệt. Chỉ sau khi có quyền đúng danh sách, gọi `quarantine --run "$RUN" --approve "$DIGEST"` với mã của đề xuất. Thay đổi giữa hai bước thì dừng và kiểm tra lại. Không giữ khóa edit-begin khi dọn.
- Tệp đi vào `RUN/quarantine-...` cùng receipt.json, không xóa vĩnh viễn. Nếu bị ngắt, kiểm tra những đường dẫn đã di chuyển, chạy refresh trước khi lập danh sách mới. Dùng resume, đối chiếu và nghiệm thu lại. Không tự xóa checkpoint, lịch sử hay vùng cách ly.
- Mỗi lô tạo bản sao dùng một lần. Kết thúc hoặc mở lại lượt sẽ kiểm dấu sở hữu và dọn thư mục tạm riêng của lô đó. Nếu dấu, inode hoặc quyền khác thì dừng để rà soát, không quét và xóa thư mục tạm chung.
