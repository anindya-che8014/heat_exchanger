from flask import Flask, render_template, request, jsonify
import math

app = Flask(__name__)

# Simplified U-values based on TEMA standards and common fluids
U_VALUES = {
    'water-water': 850,
    'steam-oil': 400,
    'gas-gas': 100,
    # Add more fluid combinations
}

def suggest_tema_type(hot_fluid_type, cold_fluid_type):
    if 'water' in hot_fluid_type and 'water' in cold_fluid_type:
        return "BEM (Fixed Tube Sheet, suitable for clean fluids)"
    if 'steam' in hot_fluid_type and 'oil' in cold_fluid_type:
        return "AES (Removable Bundle, for cleaning and maintenance)"
    return "BEU (U-tube, good for high temperature differences)"

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/calculate', methods=['POST'])
def calculate():
    try:
        mode = request.form.get('mode')
        
        hot_temp_in = float(request.form['hot_temp_in'])
        hot_flow = float(request.form['hot_flow'])
        hot_cp = float(request.form['hot_cp'])

        cold_temp_in = float(request.form['cold_temp_in'])
        cold_flow = float(request.form['cold_flow'])
        cold_cp = float(request.form['cold_cp'])
        
        hot_fluid_type = 'water'
        cold_fluid_type = 'water'

        lmtd = 0
        q_avg = 0
        calculated_temp = None

        if mode == 'temp':
            # Calculate Q and A based on all temperatures
            hot_temp_out = float(request.form['hot_temp_out'])
            cold_temp_out = float(request.form['cold_temp_out'])

            # 1. Calculate Heat Duty (Q)
            q_hot = hot_flow * (hot_cp * 1000) * (hot_temp_in - hot_temp_out)
            q_cold = cold_flow * (cold_cp * 1000) * (cold_temp_out - cold_temp_in)
            q_avg = (q_hot + q_cold) / 2

            # 2. Calculate LMTD
            delta_t1 = hot_temp_in - cold_temp_out
            delta_t2 = hot_temp_out - cold_temp_in
            if delta_t1 == delta_t2:
                lmtd = delta_t1
            elif delta_t1 <= 0 or delta_t2 <= 0:
                return jsonify({'error': 'Invalid temperatures for LMTD calculation.'}), 400
            else:
                lmtd = (delta_t1 - delta_t2) / math.log(delta_t1 / delta_t2)

        elif mode == 'q':
            # Calculate an unknown temperature and A based on Q
            q_avg = float(request.form['heat_duty_q']) * 1000
            
            # Determine which temperature is missing and calculate it
            if not request.form.get('hot_temp_out'):
                hot_temp_out = hot_temp_in - (q_avg / (hot_flow * hot_cp * 1000))
                cold_temp_out = float(request.form['cold_temp_out'])
                calculated_temp = hot_temp_out
            elif not request.form.get('cold_temp_out'):
                cold_temp_out = cold_temp_in + (q_avg / (cold_flow * cold_cp * 1000))
                hot_temp_out = float(request.form['hot_temp_out'])
                calculated_temp = cold_temp_out
            else:
                return jsonify({'error': 'Please provide either hot or cold outlet temperature to calculate.'}), 400

            # Calculate LMTD using the newly calculated temperature
            delta_t1 = hot_temp_in - cold_temp_out
            delta_t2 = hot_temp_out - cold_temp_in
            if delta_t1 == delta_t2:
                lmtd = delta_t1
            elif delta_t1 <= 0 or delta_t2 <= 0:
                return jsonify({'error': 'Invalid temperatures for LMTD calculation.'}), 400
            else:
                lmtd = (delta_t1 - delta_t2) / math.log(delta_t1 / delta_t2)
        else:
            return jsonify({'error': 'Invalid calculation mode.'}), 400

        # 3. Assume a simplified U-value based on fluid types
        u_value = U_VALUES.get(f'{hot_fluid_type}-{cold_fluid_type}', 500)

        # 4. Calculate Required Area (A)
        if lmtd > 0:
            area = q_avg / (u_value * lmtd)
        else:
            area = 0

        # 5. Simplify Pressure Drop (highly simplified model)
        pressure_drop_hot = hot_flow * 10 
        pressure_drop_cold = cold_flow * 10

        # 6. Suggest TEMA type
        tema_suggestion = suggest_tema_type(hot_fluid_type, cold_fluid_type)

        results = {
            'heat_duty': round(q_avg / 1000, 2),
            'required_area': round(area, 2),
            'hot_pressure_drop': round(pressure_drop_hot, 2),
            'cold_pressure_drop': round(pressure_drop_cold, 2),
            'tema_suggestion': tema_suggestion
        }

        # Add the calculated temperature to the results if applicable
        if calculated_temp is not None:
            results['calculated_temp'] = round(calculated_temp, 2)

        return jsonify(results)

    except (ValueError, KeyError) as e:
        return jsonify({'error': f'Invalid input: {e}. Please check your values.'}), 400

if __name__ == '__main__':
    app.run(debug=True)