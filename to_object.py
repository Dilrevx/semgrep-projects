#!/usr/bin/env python3
import json
import re
import sys
from collections import defaultdict

def transform_semgrep_to_target_format(results_file, output_file):
    with open(results_file, 'r') as f:
        data = json.load(f)
    
    # 存储结果的数据结构
    output_data = {}
    
    # 按类名分组的方法调用
    class_methods = defaultdict(lambda: defaultdict(set))
    
    for result in data.get('results', []):
        check_id = result.get('check_id', '')
        path = result.get('path', '')
        
        # 只处理方法上下文的结果
        if check_id != 'method-context-finder':
            continue
            
        message = result.get('extra', {}).get('message', '')
        
        # 从消息中提取方法名和返回类型
        method_name = None
        return_type = None
        
        for line in message.split('\n'):
            if '方法名:' in line:
                method_name = line.split('方法名:')[-1].strip()
            elif '返回类型:' in line:
                return_type = line.split('返回类型:')[-1].strip()
        
        if method_name and return_type:
            # 从文件路径提取类名
            class_name = extract_class_name(path)
            
            # 添加到对应类的数据中
            class_methods[class_name]['files'].add(path)
            class_methods[class_name]['methods'].add(f"{return_type} {method_name}")
    
    output_data["objectName"] = "Database"
    output_data['actions_count'] = 0
    output_data["actions"] = []
    # 转换为目标格式
    for class_name, class_data in class_methods.items():
        action = {
            "actionName": class_name,
            "files": []
        }
        
        # # 为每个方法创建一个action
        # for method_signature in class_data['methods']:
        #     action = {
        #         "actionName": method_signature,
        #         "files": []
        #     }
            
        # 为每个文件创建一个文件条目
        for file_path in class_data['files']:
            file_entry = {
                "fileName": file_path,
                "type": "code"
            }
            action["files"].append(file_entry)
        
        output_data["actions"].append(action)
    output_data['actions_count'] = len(output_data["actions"])
    
    # 保存转换后的结果
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(output_data, f, indent=2, ensure_ascii=False)
    
    print(f"转换完成！结果已保存到: {output_file}")
    print(f"共处理 {len(output_data)} 个类")
    
    return output_data

def extract_class_name(file_path):
    """从文件路径提取类名"""
    # 移除路径前缀，只保留包路径
    if 'sources/' in file_path:
        file_path = file_path.split('sources/')[-1]
    
    # 移除.java后缀
    if file_path.endswith('.java'):
        file_path = file_path[:-5]
    
    # 将路径分隔符替换为点，形成完整的类名
    class_name = file_path.replace('/', '.')
    
    return class_name

def analyze_sql_patterns(results_file):
    """分析SQL模式"""
    with open(results_file, 'r') as f:
        data = json.load(f)
    
    sql_patterns = defaultdict(list)
    
    for result in data.get('results', []):
        check_id = result.get('check_id', '')
        if check_id == 'simple-executequery-finder':
            message = result.get('extra', {}).get('message', '')
            path = result.get('path', '')
            
            # 提取SQL语句
            for line in message.split('\n'):
                if 'SQL参数:' in line:
                    sql_param = line.split('SQL参数:')[-1].strip()
                    class_name = extract_class_name(path)
                    
                    # 分类SQL模式
                    sql_lower = sql_param.lower()
                    if 'select' in sql_lower:
                        pattern_type = 'SELECT'
                    elif 'execute procedure' in sql_lower:
                        pattern_type = 'STORED_PROCEDURE' 
                    elif 'update' in sql_lower:
                        pattern_type = 'UPDATE'
                    elif 'insert' in sql_lower:
                        pattern_type = 'INSERT'
                    elif 'delete' in sql_lower:
                        pattern_type = 'DELETE'
                    else:
                        pattern_type = 'OTHER'
                    
                    sql_patterns[pattern_type].append({
                        'class': class_name,
                        'sql': sql_param,
                        'file': path
                    })
    
    print("\n=== SQL模式分析 ===")
    for pattern_type, queries in sql_patterns.items():
        print(f"\n{pattern_type} 查询 ({len(queries)} 个):")
        for query in queries[:3]:  # 只显示前3个
            print(f"  - {query['class']}: {query['sql'][:100]}...")
        if len(queries) > 3:
            print(f"  ... 还有 {len(queries) - 3} 个")

if __name__ == "__main__":
    input_file = sys.argv[1] if len(sys.argv) > 1 else "results.json"
    output_file = sys.argv[2] if len(sys.argv) > 2 else "transformed_results.json"
    
    # 转换格式
    transformed_data = transform_semgrep_to_target_format(input_file, output_file)
    
    # 分析SQL模式
    analyze_sql_patterns(input_file)
  