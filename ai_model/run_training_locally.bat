@echo off
echo Installing dependencies...
pip install pandas scikit-learn joblib

echo Running Training for Patient 1...
python train_model.py

echo Running Training for Patient 2...
python train_model_patient2.py

echo.
echo ==========================================
echo Training Complete. 
echo Please upload the .joblib files to Firebase Storage.
echo ==========================================
pause
