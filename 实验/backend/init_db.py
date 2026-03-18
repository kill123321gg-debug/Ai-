from app import create_app
from models.models import db, Admin

app = create_app()
with app.app_context():
    db.create_all()
    admin = Admin.query.filter_by(username='admin').first()
    if not admin:
        admin = Admin(username='admin')
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
        print('Database initialized! Admin: admin/admin123')
    else:
        print('Admin already exists')
