# Kết quả kiểm tra TrafficMind AI

Ngày kiểm tra: 01/12/2026

## Đã kiểm tra

- `python -m pytest -q`: 9/9 kiểm thử hiện có đạt.
- `python -m compileall -q .`: mã Python biên dịch không phát hiện lỗi cú pháp.
- `node --check app/static/js/app.js`: JavaScript không phát hiện lỗi cú pháp (nếu máy có Node.js).
- Đã rà soát các endpoint Flask và luồng tích hợp Random Forest với Q-Learning trong mã nguồn.

## Giới hạn kiểm tra

Môi trường đóng gói không có Flask và không truy cập được kho PyPI để cài phụ thuộc. Vì vậy chưa thể xác nhận chạy thực tế máy chủ Flask, giao diện trình duyệt, dịch vụ định vị Nominatim hoặc định tuyến OSRM trong lần kiểm tra này.

Random Forest được huấn luyện trên dữ liệu tổng hợp mô phỏng. Q-Learning chọn tuyến trong môi trường trạng thái giao thông mô phỏng và dùng thời gian dự đoán của Random Forest làm chi phí/phần thưởng. Đây chưa phải mô hình đã huấn luyện hoặc kiểm chứng bằng dữ liệu giao thông thực tế.

## Cách chạy trên Windows

Mở PowerShell tại thư mục dự án rồi chạy:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

Mở trình duyệt tại `http://127.0.0.1:5000`.

## Cách tự kiểm tra

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m compileall -q .
```

Nếu đã cài Node.js:

```powershell
node --check app/static/js/app.js
```
