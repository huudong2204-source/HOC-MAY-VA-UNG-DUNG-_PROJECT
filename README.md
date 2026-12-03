# TrafficMind AI - bản demo chạy độc lập

Ứng dụng Flask + Leaflet để tìm đường A→B, so sánh các tuyến OSRM và mô phỏng:
- Kẹt xe
- Tai nạn
- Thi công

## Chạy trên Windows PowerShell

```powershell
cd TRAFFICMIND_AI_DEMO
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

Nếu máy chỉ có Python 3.14, thay `py -3.12` bằng `py -3.14`.
Nếu PowerShell chặn kích hoạt môi trường ảo, không cần Activate; dùng trực tiếp `.venv\Scripts\python.exe` như trên.

Mở `http://127.0.0.1:5000`.

## Cách dùng
1. Có thể nhập địa điểm, hoặc bấm **Chọn điểm A/B trực tiếp trên bản đồ** rồi click vị trí muốn ghim. Sau đó bấm **Tìm đường**.
2. Chọn loại sự cố, mức độ và bấm **Thêm sự cố**; hoặc bật chế độ **Đặt sự cố trên bản đồ** rồi click bản đồ.
3. Sự cố chỉ được lưu vào mô phỏng, không tự tính lại tuyến.
4. Bấm **TÌM ĐƯỜNG MỚI** để tạo thêm các phương án đường bộ đi qua những điểm vòng quanh vùng sự cố, yêu cầu OSRM tính đường thực tế qua các điểm trung gian, rồi xếp hạng theo thời gian mô phỏng.
5. Có thể xóa từng sự cố hoặc xóa tất cả.

## Nguồn dữ liệu và giới hạn
- Tìm địa điểm: Nominatim OpenStreetMap.
- Định tuyến: OSRM public demo server.
- Bản đồ nền: OpenStreetMap tiles.
- Các dịch vụ công cộng cần Internet và có thể giới hạn tốc độ/truy cập.
- Phương tiện có 4 lựa chọn: xe máy, tàu hỏa, ô tô, xe buýt. Trong bản demo này, xe máy/ô tô/xe buýt dùng tuyến đường bộ OSRM; tàu hỏa được để chưa khả dụng vì cần nguồn định tuyến đường sắt riêng, không giả làm tuyến đường bộ.
- Sự cố là dữ liệu mô phỏng do người dùng tạo, không phải dữ liệu tai nạn/kẹt xe trực tiếp.
- OSRM trả về tuyến ứng viên; khi có sự cố, ứng dụng còn thử các waypoint ở nhiều phía ngoài bán kính ảnh hưởng và yêu cầu OSRM tính các đường đi qua waypoint đó. Các tuyến được chấm điểm theo mức gần sự cố. Do máy chủ OSRM công cộng và dữ liệu đường thực tế có giới hạn, không thể đảm bảo mọi phương án đều tránh tuyệt đối vùng sự cố; ứng dụng hiển thị các phương án thực sự được máy chủ trả về.

## Thuật toán
- Dijkstra: chọn tuyến có tổng thời gian hiệu dụng thấp nhất trong tập tuyến ứng viên.
- A*: có hàm tìm đường trên đồ thị cục bộ trong `app/routing.py`, dùng heuristic khoảng cách đường chim bay / tốc độ tối đa. Bản đồ thực tế lấy tuyến đường từ OSRM.
- Random Forest Regression: có baseline chạy được trong `app/learning.py`. Hiện baseline được huấn luyện bằng dữ liệu tổng hợp mô phỏng có nhiễu, không phải dữ liệu giao thông quan sát thực tế. Tỷ lệ chia 70% Train, 15% Validation, 15% Test được áp dụng trong hàm huấn luyện; MAE/RMSE chỉ phản ánh tập mô phỏng này.
- Q-Learning: có bộ chọn tuyến dạng bảng trong `app/learning.py`, huấn luyện 700 episode trên các tuyến ứng viên và phần thưởng dựa trên thời gian hiệu dụng mô phỏng. Đây là môi trường học tăng cường đơn giản hóa, chưa phải agent học trực tiếp từ giao thông thật.
- Cách chạy: tìm tuyến trên giao diện, sau đó bấm **CHẠY RANDOM FOREST & Q-LEARNING** để xem thời gian dự đoán, MAE/RMSE trên dữ liệu mô phỏng và giá trị Q của các tuyến.


## Phân biệt nội dung Học máy và thuật toán hỗ trợ

### Nội dung trọng tâm của môn Học máy và ứng dụng
1. **Random Forest Regression**: mô hình học có giám sát dùng để dự đoán thời gian di chuyển. Bản demo hiện huấn luyện trên dữ liệu tổng hợp mô phỏng; các chỉ số MAE/RMSE chỉ phản ánh dữ liệu mô phỏng, chưa chứng minh độ chính xác ngoài thực tế.
2. **Q-Learning**: mô hình học tăng cường dạng bảng, minh họa việc lựa chọn một tuyến trong tập tuyến ứng viên dựa trên phần thưởng là âm của thời gian di chuyển hiệu dụng. Đây là môi trường mô phỏng đơn giản, mỗi lượt kết thúc sau khi chọn một tuyến; chưa phải agent điều hướng liên tục trên mạng đường thực tế.

### Thuật toán và công nghệ hỗ trợ ứng dụng
- **A* và Dijkstra**: thuật toán tìm đường trên đồ thị, phục vụ chức năng định tuyến/đối chiếu; không phải mô hình học máy.
- **RRT**: thuật toán lập kế hoạch đường đi trong không gian mô phỏng để đề xuất waypoint; không phải học máy.
- **Haversine**: công thức tính khoảng cách địa lý; không phải mô hình học máy.
- **Quick Sort**: thuật toán sắp xếp các tuyến theo điểm đánh giá; không phải mô hình học máy.
- **Flask, Leaflet, OpenStreetMap, Nominatim, OSRM**: công nghệ và dịch vụ hỗ trợ giao diện, bản đồ, tìm địa điểm và lấy tuyến đường.

Các thuật toán hỗ trợ được giữ lại vì chúng phục vụ chức năng chính của TrafficMind AI. Khi thuyết trình môn Học máy và ứng dụng, nhóm nên tập trung trình bày Random Forest Regression và Q-Learning; các thuật toán còn lại chỉ giới thiệu là thành phần hỗ trợ hệ thống.


## Cập nhật phối hợp Random Forest và Q-Learning
- Random Forest được chọn siêu tham số dựa trên MAE của Validation; sau đó huấn luyện lại trên Train + Validation và chỉ đánh giá cuối cùng trên Test bằng MAE/RMSE.
- Q-Learning nhận thời gian dự đoán từ Random Forest làm chi phí hành động. Agent học qua các trạng thái giao thông mô phỏng `normal`, `moderate`, `severe`, với xác suất chuyển trạng thái được khai báo trong `app/learning.py`.
- Phần thưởng là âm của thời gian dự đoán; vì vậy tuyến có thời gian dự đoán thấp hơn có xu hướng nhận phần thưởng cao hơn.
- Giao diện hiển thị trạng thái hiện tại, số episode, Q-value, reward trung bình và đường reward theo nhóm episode; tuyến được Q-Learning chọn được đồng bộ với tuyến tô sáng trên bản đồ.
- Đây là mô hình học trên môi trường/dữ liệu tổng hợp phục vụ minh họa học máy. Các xác suất chuyển trạng thái và dữ liệu tổng hợp là giả định mô phỏng, không phải thống kê giao thông thực tế.
- Chạy kiểm thử: `python -m unittest discover -s tests -v`.
