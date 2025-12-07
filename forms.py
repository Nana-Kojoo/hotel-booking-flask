from datetime import date
from flask_wtf import FlaskForm
from wtforms import StringField, DecimalField, IntegerField, SelectField, TextAreaField, FileField, DateField, SubmitField, PasswordField
from wtforms.validators import DataRequired, Email, Length, NumberRange, ValidationError


class LoginForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired(), Length(max=80)])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Login")


class RoomForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired(), Length(max=120)])
    description = TextAreaField("Description", validators=[DataRequired()])
    price = DecimalField("Price (per night)", places=2, rounding=None, validators=[DataRequired(), NumberRange(min=0)])
    type = SelectField(
        "Type",
        choices=[("Single", "Single"), ("Double", "Double"), ("Suite", "Suite"), ("Family", "Family"), ("Deluxe", "Deluxe")],
        validators=[DataRequired()],
    )
    capacity = IntegerField("Capacity", validators=[DataRequired(), NumberRange(min=1, max=20)])
    status = SelectField(
        "Status",
        choices=[("Available", "Available"), ("Booked", "Booked"), ("Out of Stock", "Out of Stock")],
        validators=[DataRequired()],
    )
    image = FileField("Image")
    submit = SubmitField("Save Room")


class BookingForm(FlaskForm):
    name = StringField("Full Name", validators=[DataRequired(), Length(max=120)])
    phone = StringField("Phone", validators=[DataRequired(), Length(max=30)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=120)])
    check_in = DateField("Check-in", validators=[DataRequired()], format="%Y-%m-%d")
    duration_hours = SelectField(
        "Duration",
        choices=[("24", "24 hrs (1 day)"), ("48", "48 hrs (2 days)"), ("72", "72 hrs (3 days)"), ("96", "96 hrs (4 days)"), ("120", "120 hrs (5 days)"), ("144", "144 hrs (6 days)"), ("168", "168 hrs (7 days)")],
        validators=[DataRequired()],
    )
    payment_method = SelectField(
        "Payment",
        choices=[("On Site", "Pay on arrival"), ("Online", "Pay now")],
        validators=[DataRequired()],
    )
    submit = SubmitField("Book Now")

    def validate_check_in(self, field):
        if field.data < date.today():
            raise ValidationError("Check-in date cannot be in the past.")


class BookingStatusForm(FlaskForm):
    status = SelectField(
        "Status",
        choices=[("Pending", "Pending"), ("Approved", "Approved"), ("Completed", "Completed"), ("Cancelled", "Cancelled")],
        validators=[DataRequired()],
    )
    submit = SubmitField("Update")


class PaymentInitiateForm(FlaskForm):
    payer_phone = StringField("Payer Phone", validators=[DataRequired(), Length(max=30)])
    submit = SubmitField("Pay Now")
