from flask import Flask, render_template, request, jsonify
import numpy as np
import json
import os

# ============================================================================
# CONFIGURATION & SETUP
# ============================================================================

# Get the directory of current file and set template folder
template_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'student_result_app', 'templates')
app = Flask(__name__, template_folder=template_dir)

# ============================================================================
# STUDENT PERCEPTRON CLASS
# ============================================================================

class StudentPerceptron:
    """
    A simple perceptron neural network for binary classification of student pass/fail status.
    
    This perceptron learns to predict student outcomes based on:
    - Marks obtained (normalized 0-1)
    - Attendance percentage (normalized 0-1)
    
    The model uses supervised learning with a simple perceptron algorithm.
    """
    
    def __init__(self, learning_rate=0.01, iterations=1000):
        """
        Initialize the perceptron with training parameters.
        
        Args:
            learning_rate: Controls the magnitude of weight updates during training
            iterations: Maximum number of training iterations
        """
        self.learning_rate = learning_rate
        self.iterations = iterations
        self.weights = None
        self.bias = 0
        self.history = []
        self._train_perceptron()
    
    def _train_perceptron(self):
        """
        Train the perceptron on historical student data.
        
        Training data: 
        - X: [marks (0-1), attendance (0-1)]
        - y: Output (0=fail, 1=pass)
        
        Uses the perceptron learning rule to adjust weights and bias
        until convergence or maximum iterations reached.
        """
        # Training dataset: 15 sample student records
        X = np.array([
            [0.35, 0.75], [0.40, 0.80], [0.50, 0.85], [0.60, 0.90], [0.70, 0.95],
            [0.80, 1.0],  [0.90, 0.95], [0.95, 1.0],  [0.30, 0.70], [0.45, 0.65],
            [0.55, 0.88], [0.75, 0.92], [0.85, 0.98], [0.20, 0.60], [0.65, 0.85]
        ])
        y = np.array([0, 0, 1, 1, 1, 1, 1, 1, 0, 0, 1, 1, 1, 0, 1])
        
        # Initialize weights randomly and bias to zero
        self.weights = np.random.randn(2) * 0.01
        self.bias = 0
        
        # Training loop
        for iteration in range(self.iterations):
            errors = 0
            
            # Process each training sample
            for xi, target in zip(X, y):
                # Compute the weighted sum of inputs
                z = np.dot(xi, self.weights) + self.bias
                
                # Make binary prediction using step function
                prediction = 1 if z > 0.5 else 0
                
                # Calculate prediction error
                error = target - prediction
                
                # Update weights and bias if prediction was incorrect
                if error != 0:
                    self.weights += self.learning_rate * error * xi
                    self.bias += self.learning_rate * error
                    errors += 1
            
            # Calculate and record training accuracy
            accuracy = ((len(y) - errors) / len(y)) * 100
            self.history.append({
                'iteration': iteration + 1,
                'accuracy': round(accuracy, 2),
                'errors': errors
            })
            
            # Stop early if perfect accuracy is reached
            if errors == 0:
                break
    
    def predict(self, marks_normalized, attendance_normalized):
        """
        Make a prediction for a new student using the trained perceptron.
        
        Args:
            marks_normalized: Student marks (0-1)
            attendance_normalized: Student attendance (0-1)
        
        Returns:
            Dictionary containing:
            - prediction: Binary output (1=pass, 0=fail)
            - probability: Sigmoid probability (0-100%)
            - z_score: Net input value
            - weights: Current network weights
            - bias: Current bias term
        """
        # Compute weighted sum of inputs
        z = np.dot([marks_normalized, attendance_normalized], self.weights) + self.bias
        
        # Calculate probability using sigmoid function
        probability = 1 / (1 + np.exp(-z))
        
        # Make binary prediction
        prediction = 1 if z > 0.5 else 0
        
        return {
            'prediction': prediction,
            'probability': round(probability * 100, 2),
            'z_score': round(z, 3),
            'weights': [round(w, 3) for w in self.weights],
            'bias': round(self.bias, 3)
        }


# ============================================================================
# INITIALIZE PERCEPTRON
# ============================================================================

student_perceptron = StudentPerceptron()

# ============================================================================
# FLASK ROUTES
# ============================================================================

@app.route('/')
def home():
    """Render the home page with input form and information."""
    return render_template('index.html')


@app.route('/result', methods=['POST'])
def result():
    """
    Process student input and display prediction result.
    
    Validates input, normalizes values, makes prediction using trained perceptron,
    and returns detailed result page with analysis.
    
    Returns:
        Rendered result.html template with prediction details or error page.
    """
    try:
        # Extract and clean user input
        roll_no = request.form.get('roll_no', '').strip()
        name = request.form.get('name', '').strip()
        marks = int(request.form.get('marks', 0))
        attendance = int(request.form.get('attendance', 0))
        
        # =====================================================================
        # INPUT VALIDATION
        # =====================================================================
        if not roll_no or not name:
            return render_template('index.html', error="Please fill in all fields"), 400
        
        if not (0 <= marks <= 100 and 0 <= attendance <= 100):
            return render_template('index.html', 
                                 error="Marks and attendance must be between 0-100"), 400
        
        # =====================================================================
        # NORMALIZATION & PREDICTION
        # =====================================================================
        # Normalize inputs to 0-1 range
        marks_normalized = marks / 100.0
        attendance_normalized = attendance / 100.0
        
        # Get perceptron prediction
        perceptron_result = student_perceptron.predict(marks_normalized, attendance_normalized)
        
        # =====================================================================
        # RESULT INTERPRETATION
        # =====================================================================
        if perceptron_result['prediction'] == 1:
            # ========== PASS SCENARIO ==========
            status = "PASS"
            status_color = "success"
            emoji = "✅"
            message = f"Congratulations! The perceptron predicts you've PASSED with {perceptron_result['probability']}% confidence!"
            advice = "🎉 Keep maintaining this level of performance!"
        else:
            # ========== FAIL SCENARIO ==========
            if marks < 35:
                status = "FAIL (Low Marks)"
                emoji = "❌"
                message = f"The perceptron suggests you need more study. Current prediction confidence: {100 - perceptron_result['probability']}%"
                advice = "📚 Focus on understanding core concepts and practice more problems."
            elif attendance < 75:
                status = "FAIL (Low Attendance)"
                emoji = "⚠️"
                message = f"Attendance is crucial! The perceptron emphasizes attendance importance (Confidence: {100 - perceptron_result['probability']}%)"
                advice = "📌 Attend classes regularly - it significantly impacts your performance."
            else:
                status = "FAIL"
                emoji = "❌"
                message = f"The perceptron predicts FAIL. Re-evaluate your study strategy."
                advice = "💡 Try different learning methods and seek help from instructors."
            
            status_color = "warning" if attendance < 75 else "danger"
        
        # =====================================================================
        # RENDER RESULT PAGE
        # =====================================================================
        return render_template('result.html', 
                             roll_no=roll_no,
                             name=name, 
                             marks=marks, 
                             attendance=attendance,
                             status=status,
                             status_color=status_color,
                             emoji=emoji,
                             message=message,
                             advice=advice,
                             perceptron_result=json.dumps(perceptron_result),
                             perceptron_accuracy=round(student_perceptron.history[-1]['accuracy'], 2) if student_perceptron.history else 0)
    
    except ValueError:
        return render_template('index.html', 
                             error="Invalid input. Please enter valid numbers."), 400
    except Exception as e:
        return render_template('index.html', 
                             error=f"An error occurred: {str(e)}"), 500


@app.route('/api/perceptron-info')
def perceptron_info():
    """
    Return perceptron training information for visualization.
    
    Returns:
        JSON with training history, final accuracy, and total iterations
    """
    return jsonify({
        'history': student_perceptron.history[-10:],  # Last 10 iterations
        'final_accuracy': student_perceptron.history[-1]['accuracy'] if student_perceptron.history else 0,
        'total_iterations': len(student_perceptron.history)
    })


# ============================================================================
# APPLICATION ENTRY POINT
# ============================================================================

if __name__ == '__main__':
    # Display startup information
    print("\n" + "="*60)
    print("🤖 PERCEPTRON LEARNING FRAMEWORK - STARTING UP")
    print("="*60)
    print("📚 Educational Machine Learning Application")
    print(f"🌐 Visit: http://127.0.0.1:5000/")
    print("-"*60)
    print(f"✓ Perceptron trained in {len(student_perceptron.history)} iterations")
    print(f"✓ Final Model Accuracy: {student_perceptron.history[-1]['accuracy']}%")
    print(f"✓ Learned Weights: {[round(w, 4) for w in student_perceptron.weights]}")
    print(f"✓ Bias Term: {round(student_perceptron.bias, 4)}")
    print("="*60 + "\n")
    
    # Start Flask development server
    app.run(host='127.0.0.1', port=5000, debug=True)
