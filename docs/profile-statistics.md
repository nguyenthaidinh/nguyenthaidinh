# Dữ liệu thống kê profile

Các card SVG có ngày xác minh, được tạo tại repo. Workflow `Update profile statistics` chạy mỗi ngày khoảng **07:23 giờ Việt Nam** (00:23 UTC); GitHub có thể chạy trễ. Workflow có quyền cập nhật và đẩy riêng các file số liệu và card lên `main`. Cũng có thể chạy bằng nút **Run workflow** trong tab Actions.

- **Tổng repository** = repo public + repo private thuộc tài khoản. Repository không đồng nghĩa với một sản phẩm hoàn chỉnh.
- **Public repos**: `public_repos` từ GitHub REST API; bao gồm fork nếu có.
- **Private repos**: `owned_private_repos`, đối chiếu với GraphQL `repositories(privacy: PRIVATE, ownerAffiliations: OWNER).totalCount`. Chỉ công khai số tổng.
- **Commit năm YYYY**: `totalCommitContributions` từ **00:00 ngày 01/01 của năm hiện tại theo giờ Việt Nam** đến lúc cập nhật. Năm tự chuyển sau giao thừa Việt Nam. Đây là commit được GitHub tính vào đóng góp, không phải tổng commit trên mọi nhánh hoặc tổng contributions. Tên card và khoảng ngày luôn cho biết kỳ thống kê thực tế.
- **Ngôn ngữ hay dùng**: số repo public mà GitHub nhận diện ngôn ngữ đó là ngôn ngữ chính. Bỏ qua fork và repo chưa nhận diện được ngôn ngữ. Tỷ lệ không biểu thị trình độ hoặc tỷ lệ dòng code; không truy cập mã nguồn private.

## Quyền đọc cho workflow

`GITHUB_TOKEN` có sẵn dùng để đọc dữ liệu công khai và đẩy card lên repo này. Token đó không có quyền xem đầy đủ số liệu riêng tư của tài khoản.

Để tự cập nhật cả repo private và commit trong năm, thêm repository secret **`PROFILE_STATS_TOKEN`** tại [Settings → Secrets and variables → Actions](https://github.com/nguyenthaidinh/nguyenthaidinh/settings/secrets/actions). Dùng token của đúng chủ tài khoản, có quyền đọc thông tin tài khoản và metadata cần thiết của toàn bộ repo thuộc tài khoản. Script đối chiếu số private giữa REST và GraphQL trước khi xuất dữ liệu.

Nếu thiếu secret, workflow vẫn cập nhật repo public và ngôn ngữ, đồng thời ghi cảnh báo trong Actions; số private và commit giữ nguyên bản xác minh cùng ngày cũ. Không thay bằng số 0 hoặc đánh dấu là vừa xác minh.

Token chỉ được dùng trong bước đọc API, không dùng để push. Push sử dụng `GITHUB_TOKEN` với quyền `contents: write` ở riêng job cập nhật. Workflow không chạy trên pull request từ bên ngoài; các action được ghim theo commit.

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
