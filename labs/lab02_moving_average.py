# Lab 2: three-month moving average forecast and its error. Invented numbers.
sales = [210, 225, 198, 240, 252, 236, 260, 275, 268, 290, 284, 301]

errors = []
for i in range(3, len(sales)):
    forecast = sum(sales[i - 3:i]) / 3
    errors.append(abs(sales[i] - forecast))
mae = sum(errors) / len(errors)
next_month = sum(sales[-3:]) / 3
print(f"Mean absolute error over {len(errors)} months: {mae:.1f}")
print(f"Forecast for next month: {next_month:.1f}")
