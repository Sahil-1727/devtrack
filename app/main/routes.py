from flask import render_template, Blueprint, redirect, url_for, flash, request, jsonify, current_app
from flask_login import login_required, current_user
from app import db, bcrypt
from app.models import User, Application
from app.main.forms import ApplicationForm, UpdateProfileForm, ChangePasswordForm
from app.main.assistant import answer_question, AssistantError
from app.frontend import application_data, field_data, render_frontend


main = Blueprint('main', __name__)


@main.route('/')
@main.route('/home')
def home():
    stats = {
        'total_users': User.query.count(),
        'total_applications': Application.query.count()
    }
    return render_frontend('home', 'Home', stats=stats)


@main.route('/dashboard')
@login_required
def dashboard():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '', type=str)
    status_filter = request.args.get('status', 'All')
    per_page = 5

    query = Application.query.filter_by(user_id=current_user.id)

    if search:
        query = query.filter(
            Application.company.ilike(f'%{search}%') |
            Application.role.ilike(f'%{search}%')
        )

    if status_filter != 'All':
        query = query.filter_by(status=status_filter)

    pagination = query.order_by(
        Application.date_applied.desc()
    ).paginate(page=page, per_page=per_page, error_out=False)

    applications = pagination.items

    all_applications = Application.query.filter_by(user_id=current_user.id).all()

    stats = {
        'total': len(all_applications),
        'applied': len([a for a in all_applications if a.status == 'Applied']),
        'interviews': len([a for a in all_applications if a.status == 'Interview']),
        'offers': len([a for a in all_applications if a.status == 'Offer']),
        'rejected': len([a for a in all_applications if a.status == 'Rejected'])
    }
    profile_fields = ('college', 'branch', 'graduation_year', 'cgpa', 'skills')
    profile_complete = sum(bool(getattr(current_user, field)) for field in profile_fields)

    return render_frontend('dashboard', 'Dashboard',
        applications=[application_data(app) for app in applications],
        stats=stats,
        status_filter=status_filter,
        pagination={
            'total': pagination.total, 'page': pagination.page,
            'pages': pagination.pages, 'has_prev': pagination.has_prev,
            'has_next': pagination.has_next,
            'prev_num': pagination.prev_num, 'next_num': pagination.next_num,
            'page_numbers': list(pagination.iter_pages(left_edge=1, right_edge=1, left_current=2, right_current=2)),
        },
        search=search,
        profile_complete=profile_complete,
        assistant_enabled=bool(current_app.config.get('GROQ_API_KEY'))
    )


@main.route('/assistant/ask', methods=['POST'])
@login_required
def ask_assistant():
    if request.content_length and request.content_length > 12000:
        return jsonify(error='Question is too large.'), 413
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error='Send a question as JSON.'), 400
    if data.get('consent') is not True:
        return jsonify(error='Please agree to share your career profile with the AI provider first.'), 400
    history = data.get('history', [])
    if not isinstance(history, list):
        return jsonify(error='Invalid conversation history.'), 400
    try:
        answer, used_model = answer_question(current_user, data.get('question'), history)
    except AssistantError as exc:
        return jsonify(error=str(exc)), exc.status
    return jsonify(answer=answer, used_model=used_model)


@main.route('/application/new', methods=['GET', 'POST'])
@login_required
def new_application():
    form = ApplicationForm()
    
    if form.validate_on_submit():
        application = Application(
            company=form.company.data,
            role=form.role.data,
            status=form.status.data,
            location=form.location.data,
            job_type=form.job_type.data,
            salary=form.salary.data,
            source=form.source.data,
            notes=form.notes.data,
            user_id=current_user.id
        )

        db.session.add(application)
        db.session.commit()
        flash('Application added!', 'success')
        return redirect(url_for('main.dashboard'))
    
    return render_frontend('application', 'Add Application', mode='new', fields=field_data(form, ('company', 'role', 'status', 'location', 'job_type', 'salary', 'source', 'notes')))

@main.route('/application/edit/<int:application_id>', methods=['GET', 'POST'])
@login_required
def edit_application(application_id):
    application = Application.query.get_or_404(application_id)

    if application.user_id != current_user.id:
        flash('You cannot edit the application','danger')
        return redirect(url_for('main.dashboard'))
    
    form = ApplicationForm(obj=application)

    if form.validate_on_submit():
        application.company = form.company.data
        application.role = form.role.data
        application.status = form.status.data
        application.location = form.location.data
        application.job_type = form.job_type.data
        application.salary = form.salary.data
        application.source = form.source.data
        application.notes = form.notes.data
        db.session.commit()
        flash('Application updated!', 'success')
        return redirect(url_for('main.dashboard'))

    return render_frontend('application', 'Edit Application', mode='edit', application=application_data(application), fields=field_data(form, ('company', 'role', 'status', 'location', 'job_type', 'salary', 'source', 'notes')))


@main.route('/application/delete/<int:application_id>', methods=['POST'])
@login_required
def delete_application(application_id):
    application = Application.query.get_or_404(application_id)
    
    # Security check — make sure user owns this application
    if application.user_id != current_user.id:
        flash('You cannot delete this application.', 'danger')
        return redirect(url_for('main.dashboard'))
    
    db.session.delete(application)
    db.session.commit()
    flash('Application deleted.', 'success')
    return redirect(url_for('main.dashboard'))


@main.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    profile_form = UpdateProfileForm()
    password_form = ChangePasswordForm()

    if profile_form.validate_on_submit() and request.form.get('form_type') == 'update_profile':
        current_user.username = profile_form.username.data
        current_user.email = profile_form.email.data
        current_user.college = profile_form.college.data
        current_user.branch = profile_form.branch.data
        current_user.graduation_year = profile_form.graduation_year.data
        current_user.cgpa = profile_form.cgpa.data
        current_user.backlogs = profile_form.backlogs.data
        current_user.internship_count = profile_form.internship_count.data
        current_user.project_count = profile_form.project_count.data
        current_user.skills = profile_form.skills.data
        db.session.commit()
        flash('Profile updated!', 'success')
        return redirect(url_for('main.profile'))

    if password_form.validate_on_submit() and request.form.get('form_type') == 'change_password':
        if bcrypt.check_password_hash(current_user.password, password_form.current_password.data):
            current_user.password = bcrypt.generate_password_hash(
                password_form.new_password.data
            ).decode('utf-8')
            db.session.commit()
            flash('Password changed!', 'success')
            return redirect(url_for('main.profile'))
        else:
            flash('Current password is incorrect.', 'danger')

    if request.method == 'GET':
        profile_form.username.data = current_user.username
        profile_form.email.data = current_user.email
        profile_form.college.data = current_user.college
        profile_form.branch.data = current_user.branch
        profile_form.graduation_year.data = current_user.graduation_year
        profile_form.cgpa.data = current_user.cgpa
        profile_form.backlogs.data = current_user.backlogs
        profile_form.internship_count.data = current_user.internship_count
        profile_form.project_count.data = current_user.project_count
        profile_form.skills.data = current_user.skills

    total_apps = Application.query.filter_by(user_id=current_user.id).count()

    return render_frontend('profile', 'Profile',
        profile={
            'username': current_user.username, 'email': current_user.email,
            'college': current_user.college, 'branch': current_user.branch,
            'graduation_year': current_user.graduation_year, 'cgpa': current_user.cgpa,
            'backlogs': current_user.backlogs, 'internship_count': current_user.internship_count,
            'project_count': current_user.project_count, 'skills': current_user.skills_list(),
        },
        profile_fields=field_data(profile_form, ('username', 'email', 'college', 'branch', 'graduation_year', 'cgpa', 'backlogs', 'internship_count', 'project_count', 'skills')),
        password_fields=field_data(password_form, ('current_password', 'new_password', 'confirm_password')),
        total_apps=total_apps)
