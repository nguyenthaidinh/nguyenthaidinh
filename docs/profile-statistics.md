# Dữ liệu thống kê profile

Các card SVG là bản số liệu có ngày xác minh, được tạo tại repo. Không có workflow chạy định kỳ hoặc quyền ghi tự động.

- **Tổng repository** = repo public + repo private thuộc tài khoản. Repository không đồng nghĩa với một sản phẩm hoàn chỉnh.
- **Public repos**: `public_repos` từ GitHub REST API; bao gồm fork nếu có.
- **Private repos**: `owned_private_repos`, đối chiếu với GraphQL `repositories(privacy: PRIVATE, ownerAffiliations: OWNER).totalCount`. Chỉ công khai số tổng.
- **Commit contributions**: `totalCommitContributions` trong cửa sổ 365 ngày kết thúc tại ngày xác minh. Đây là commit được GitHub tính vào đóng góp, không phải tổng commit trên mọi nhánh hoặc tổng contributions.
- **Ngôn ngữ hay dùng**: số repo public mà GitHub nhận diện ngôn ngữ đó là ngôn ngữ chính. Bỏ qua fork và repo chưa nhận diện được ngôn ngữ. Tỷ lệ không biểu thị trình độ hoặc tỷ lệ dòng code; không truy cập mã nguồn private.

## Cập nhật thủ công

Chạy từ máy đã đăng nhập GitHub để xác minh lại tất cả số liệu. Credential chỉ được dùng trong bộ nhớ:

```powershell
python scripts/update_profile.py --git-credential
```

Script xác nhận đúng chủ tài khoản và đối chiếu số repo private trước khi xuất dữ liệu. File `.github/profile-stats.json` chỉ chứa số liệu tổng hợp, không chứa credential, tên hoặc đường dẫn repo private. Sau khi kiểm tra kết quả, commit và push các file thay đổi theo cách thông thường; script không tự commit hay push.

Chỉ cập nhật số public và ngôn ngữ (giữ nguyên ngày xác minh private và commit):

```powershell
python scripts/update_profile.py
```

Render lại từ dữ liệu đã lưu mà không gọi API:

```powershell
python scripts/update_profile.py --render-only
```

## Tham khảo thiết kế

- [liotnu.com](https://liotnu.com): nội dung, nhận diện Lio và portfolio.
- [Awesome GitHub Profile README](https://github.com/abhisheknaiidu/awesome-github-profile-readme): cách phân cấp nội dung.
- [Readme Typing SVG](https://github.com/DenverCoder1/readme-typing-svg): cách tạo nhịp chữ bằng SVG.
- [Metrics](https://github.com/lowlighter/metrics): cách nhóm số liệu.

Các banner, animation và card trong repo được thiết kế riêng, không sao chép mã của các dự án trên.
