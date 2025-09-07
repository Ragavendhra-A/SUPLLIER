from flask import Flask, render_template, request, jsonify
import pandas as pd
import os
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

UPLOAD_FOLDER = 'uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({'success': False, 'message': 'No file part'})

    file = request.files['file']
    if file.filename == '':
        return jsonify({'success': False, 'message': 'No selected file'})

    filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
    file.save(filepath)

    try:
        data = pd.read_csv(filepath)
        required_columns = ['Supplier', 'Material', 'Approval Status', 'Experience (Years)', 'Quality', 'Delivery Days']
        if not all(col in data.columns for col in required_columns):
            return jsonify({'success': False, 'message': 'CSV file missing required columns.'})

        approved_suppliers = data[data['Approval Status'] == 'Approved'].copy()
        if approved_suppliers.empty:
            return jsonify({'success': False, 'message': 'No approved suppliers found in the CSV.'})

        approved_suppliers['Composite Score'] = (
            0.5 * approved_suppliers['Quality'] +
            0.3 * approved_suppliers['Experience (Years)'] -
            0.2 * approved_suppliers['Delivery Days']
        )

        best_supplier = approved_suppliers.loc[approved_suppliers['Composite Score'].idxmax()]
        best_supplier_data = {
            'Supplier': best_supplier['Supplier'],
            'Material': best_supplier['Material'],
            'Score': round(best_supplier['Composite Score'], 2)
        }

        top_suppliers = approved_suppliers.groupby('Material').apply(
            lambda x: x.nlargest(3, 'Composite Score')
        ).reset_index(drop=True)

        top_suppliers_data = top_suppliers[['Material', 'Supplier', 'Composite Score']].rename(
            columns={'Composite Score': 'Score'}
        ).to_dict(orient='records')

        return jsonify({
            'success': True,
            'bestSupplier': best_supplier_data,
            'topSuppliers': top_suppliers_data
        })

    except Exception as e:
        print(f"Error: {e}")
        return jsonify({'success': False, 'message': str(e)})

if __name__ == '__main__':
    app.run(debug=True)