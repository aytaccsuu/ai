import os

file_path = r'c:\Users\HP\Desktop\ai\trading_system\professional_dashboard_v2.py'

with open(file_path, 'r', encoding='utf-8') as f:
    lines = f.readlines()

new_lines = []
i = 0
while i < len(lines):
    line = lines[i]
    
    # Identify the problematic boilerplate pattern
    # "        response_time_ms = int((time.time() * 1000) - start_time_ms)"
    # with 8 spaces indentation (standard for inside a route function)
    
    if "response_time_ms = int((time.time() * 1000) - start_time_ms)" in line:
        # Check current indentation
        current_indent = len(line) - len(line.lstrip())
        
        # Look ahead for over-indented lines
        next_i = i + 1
        while next_i < len(lines):
            next_line = lines[next_i]
            if next_line.strip() == "":
                next_i += 1
                continue
            
            next_indent = len(next_line) - len(next_line.lstrip())
            
            # If the next line is more indented than it should be relative to this one
            if "if DB_LOGGER_ENABLED and db_logger:" in next_line or "return jsonify(" in next_line:
                if next_indent > current_indent:
                    # Fix it
                    lines[next_i] = " " * current_indent + next_line.lstrip()
                    # Also check the line after that (inside the logger if)
                    if next_i + 1 < len(lines) and "db_logger.log_" in lines[next_i + 1]:
                         lines[next_i + 1] = " " * (current_indent + 4) + lines[next_i + 1].lstrip()
                         next_i += 1
                next_i += 1
            else:
                break
                
    new_lines.append(lines[i])
    i += 1

with open(file_path, 'w', encoding='utf-8') as f:
    f.writelines(new_lines)

print("Comprehensive indentation fix completed.")
