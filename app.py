from flask import Flask, render_template, request, jsonify 
from model import train_model, predict_performance
import os
from pymongo import MongoClient
app = Flask(__name__)

# MongoDB Setup
client = MongoClient('mongodb://localhost:27017/')
db = client['employee_performance']
collection = db['employees']

# HTML Page Routes
@app.route("/")
def home():
    return render_template('index.html')

@app.route("/add")
def add_employee_form():
    return render_template('add_employee.html')

@app.route("/view")
def view_employees():
    employees = list(collection.find({}, {"_id": 0}))
    for emp in employees:
        try:
            attendance = int(emp.get('attendance', 0))
            task_score = int(emp.get('task_score', 0))
            teamwork_score = int(emp.get('teamwork_score', 0))
            feedback_score = int(emp.get('feedback_score', 0))

            predicted_score, predicted_category = predict_performance(
                attendance, task_score, teamwork_score, feedback_score
            )

            emp['predicted_score'] = predicted_score
            emp['predicted_category'] = predicted_category
        except Exception as e:
            emp['predicted_score'] = "N/A"
            emp['predicted_category'] = "N/A"
            print(f"Prediction failed for {emp.get('name')}: {e}")
    return render_template('view.html', employees=employees)

@app.route("/update")
def update_form():
    return render_template('update.html')

@app.route("/delete")
def delete_form():
    return render_template('delete.html')


# Train models
@app.route('/train', methods=['POST'])
def train():
    try:
        data = request.json.get('data')
        if not data:
            return jsonify({'error': 'No data provided for training'}), 400
        message = train_model(data)
        return jsonify({'message': message}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

#predict 
@app.route("/predict", methods=["GET", "POST"])
def predict():
    if request.method == "POST":
        emp_id = request.form.get("emp_id")

        if not emp_id:
            return render_template("predict.html", error="Employee ID is required.", score="N/A", category="N/A", employee=None)
        
        # Fetch employee document from MongoDB
        employee = collection.find_one({"emp_id": emp_id})
        if not employee:
            return render_template("predict.html", error="Employee not found", score="N/A", category="N/A", employee=None)

        try:
            # Extract features from the document
            attendance = int(employee["attendance"])
            task_score = int(employee["task_score"])
            teamwork_score = int(employee["teamwork_score"])
            feedback_score = int(employee["feedback_score"])
        except KeyError:
            return render_template("predict.html", error="Missing data for prediction", score="N/A", category="N/A", employee=employee)

        # Predict performance
        predicted_score, predicted_category = predict_performance(
            attendance, task_score, teamwork_score, feedback_score
        )

        # Save predictions to MongoDB
        collection.update_one(
            {"employee_id": emp_id},
            {
                "$set": {
                    "predicted_score": predicted_score,
                    "predicted_category": predicted_category
                }
            }
        )

        return render_template(
            "predict.html",
            score=predicted_score,
            category=predicted_category,
            employee=employee,
            error=None
        )
    
    # If GET request, show the form to input employee ID
    return render_template("predict.html", error=None, score="N/A", category="N/A", employee=None)


# CRUD - Add employee (HTML Form)
@app.route('/employees', methods=['POST'])
def add_employee():
    try:
        employee_data = {
            'emp_id': request.form.get('emp_id'),
            'name': request.form.get('name'),
            'department': request.form.get('department'),
            'join_date': request.form.get('join_date'),
            'attendance': int(request.form.get('attendance')),
            'task_score': int(request.form.get('task_score')),
            'teamwork_score': int(request.form.get('teamwork_score')),
            'feedback_score': int(request.form.get('feedback_score'))
        }

        # Check for missing fields
        missing = [k for k, v in employee_data.items() if v is None]
        if missing:
            return jsonify({'error': f'Missing fields: {", ".join(missing)}'}), 400

        if collection.find_one({"emp_id": employee_data['emp_id']}):
            return jsonify({'error': 'Employee ID already exists'}), 400

        # Predict performance
        predicted_score, predicted_category = predict_performance(
            employee_data['attendance'],
            employee_data['task_score'],
            employee_data['teamwork_score'],
            employee_data['feedback_score']
        )

        # Add predictions to the employee data
        employee_data['predicted_score'] = predicted_score
        employee_data['predicted_category'] = predicted_category

        # Save to MongoDB
        collection.insert_one(employee_data)

        return jsonify({'message': 'Employee added successfully'}), 201

    except Exception as e:
        return jsonify({'error': str(e)}), 500


# Get all employees
@app.route('/employees', methods=['GET'])
def get_all_employees():
    employees = list(collection.find())
    for emp in employees:
        emp['_id'] = str(emp['_id'])
    return jsonify({'employees': employees}), 200


# Get specific employee
@app.route('/employees/<emp_id>', methods=['GET'])
def get_employee(emp_id):
    try:
        employee = collection.find_one({"emp_id": emp_id})
        if not employee:
            return jsonify({'error': 'Employee not found'}), 404
        employee.pop('_id', None)
        return jsonify({'employee': employee}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# Handle update from HTML form (method="POST")
@app.route('/update-employee', methods=['POST'])
def update_employee_form():
    try:
        emp_id = request.form.get('emp_id')
        updated_data = {
            'name': request.form.get('name'),
            'department': request.form.get('department'),
            'join_date': request.form.get('join_date'),
            'attendance': int(request.form.get('attendance')),
            'task_score': int(request.form.get('task_score')),
            'teamwork_score': int(request.form.get('teamwork_score')),
            'feedback_score': int(request.form.get('feedback_score')),
        }

        employee = collection.find_one({"emp_id": emp_id})
        if not employee:
            return "Employee not found"

        predicted_score, predicted_category = predict_performance(
            updated_data['attendance'],
            updated_data['task_score'],
            updated_data['teamwork_score'],
            updated_data['feedback_score']
        )

        updated_data['predicted_score'] = predicted_score
        updated_data['predicted_category'] = predicted_category

        collection.update_one({"emp_id": emp_id}, {"$set": updated_data})
        return "Employee updated successfully"
    except Exception as e:
        return str(e)


# Handle delete from HTML form (method="POST")
@app.route('/delete-employee', methods=['POST'])
def delete_employee_form():
    try:
        emp_id = request.form.get('emp_id')
        result = collection.delete_one({"emp_id": emp_id})
        if result.deleted_count == 0:
            return "Employee not found"
        return "Employee deleted successfully"
    except Exception as e:
        return str(e)


# Run app
if __name__ == '__main__':
    if not os.path.exists('score_model.pkl') or not os.path.exists('category_model.pkl'):
        print("⚠️ Warning: Models not found. Please train them using /train route.")
    app.run(debug=True)
