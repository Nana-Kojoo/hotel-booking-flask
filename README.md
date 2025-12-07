# Hotel / Guesthouse Booking (Flask)

## Setup
1. Create and activate a virtualenv (Python 3.10+).
2. Install deps:
   ```bash
   pip install flask flask_sqlalchemy flask_wtf flask_login werkzeug
   ```
3. Run the app:
   ```bash
   python app.py
   ```
   
4. App seeds on first run:
   - Admin user: `admin` / `admin123`
   - Sample rooms.

## Routes
- Public: `/rooms`, `/room/<id>`, `/book/<id>`
- Admin: `/admin/login`, `/admin/dashboard`, `/admin/rooms`, `/admin/add-room`, `/admin/edit-room/<id>`, `/admin/bookings`, `/admin/booking/<id>`

## Notes
- Images stored in `uploads/` (max 4 MB; png/jpg/jpeg/gif).
- Booking creation sets room to `Booked`; cancelling/completing releases it to `Available`.
- Guests choose payment method: `Pay on arrival` (status `Unpaid`) or `Pay now` (mock online payment, auto-marked `Paid` with reference). No real payment gateway is integrated.
- Bookings are made in 24-hour blocks (choose 24/48/72 hrs, etc.). Total = room price × number of 24-hour blocks.
- To change secret or DB, set env vars `SECRET_KEY`, `DATABASE_URL`.

Database changes: if you ran the app before this update, delete the old `hotel.db` to pick up new booking payment columns (or migrate manually).
