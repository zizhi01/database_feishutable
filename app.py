from flask import Flask, render_template, jsonify, request
import requests
import time
from config import Config

app = Flask(__name__)
app.config.from_object(Config)

# 缓存相关
_cache = {}
_cache_time = {}


def get_feishu_token():
    """获取飞书访问令牌"""
    url = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
    headers = {
        "Content-Type": "application/json; charset=utf-8"
    }
    data = {
        "app_id": Config.FEISHU_APP_ID,
        "app_secret": Config.FEISHU_APP_SECRET
    }
    
    response = requests.post(url, headers=headers, json=data)
    if response.status_code == 200:
        result = response.json()
        if result.get("code") == 0:
            return result.get("tenant_access_token")
    return None


def get_table_records():
    """从飞书多维表格获取记录"""
    # 检查缓存
    cache_key = "table_records"
    current_time = time.time()
    if cache_key in _cache and current_time - _cache_time.get(cache_key, 0) < Config.CACHE_TIMEOUT:
        return _cache[cache_key]
    
    token = get_feishu_token()
    if not token:
        return []
    
    url = f"https://open.feishu.cn/open-apis/bitable/v1/apps/{Config.BASE_ID}/tables/{Config.TABLE_ID}/records"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json; charset=utf-8"
    }
    
    records = []
    page_token = None
    
    while True:
        params = {"page_size": 100}
        if page_token:
            params["page_token"] = page_token
        
        response = requests.get(url, headers=headers, params=params)
        if response.status_code == 200:
            result = response.json()
            if result.get("code") == 0:
                data = result.get("data", {})
                items = data.get("items", [])
                records.extend(items)
                
                page_token = data.get("page_token")
                if not page_token or not data.get("has_more", False):
                    break
            else:
                break
        else:
            break
    
    # 更新缓存
    _cache[cache_key] = records
    _cache_time[cache_key] = current_time
    
    return records


def parse_record(record):
    """解析单条记录"""
    fields = record.get("fields", {})
    
    def get_field_value(field_name, default=""):
        """获取字段值，支持多种字段名和格式"""
        # 尝试多种可能的字段名
        possible_names = [field_name, field_name.lower(), field_name.upper()]
        
        for name in possible_names:
            if name in fields:
                value = fields[name]
                # 如果是列表，取第一个元素
                if isinstance(value, list):
                    value = value[0] if value else ""
                # 如果是字典，尝试获取文本值
                if isinstance(value, dict):
                    value = value.get("text", value.get("value", ""))
                # 转换为字符串
                if value:
                    return str(value)
        return default
    
    # 根据字段名获取数据（支持多种字段名格式）
    title = get_field_value("标题") or get_field_value("title")
    quote = get_field_value("金句输出") or get_field_value("金句") or get_field_value("quote")
    summary = get_field_value("概要内容输出") or get_field_value("概要") or get_field_value("summary")
    content = get_field_value("文章内容") or get_field_value("内容") or get_field_value("content")
    
    return {
        "record_id": record.get("record_id", ""),
        "title": title,
        "quote": quote,
        "summary": summary,
        "content": content
    }


@app.route('/')
def index():
    """首页"""
    records = get_table_records()
    articles = [parse_record(record) for record in records]
    
    # 按记录ID排序（最新的在前）
    articles.reverse()
    
    return render_template('index.html', articles=articles)


@app.route('/article/<record_id>')
def article_detail(record_id):
    """文章详情页"""
    records = get_table_records()
    
    # 查找对应的记录
    article = None
    for record in records:
        if record.get("record_id") == record_id:
            article = parse_record(record)
            break
    
    if not article:
        return "文章不存在", 404
    
    return render_template('detail.html', article=article)


@app.route('/api/articles')
def api_articles():
    """API接口：获取所有文章"""
    records = get_table_records()
    articles = [parse_record(record) for record in records]
    articles.reverse()
    return jsonify(articles)


@app.route('/api/save-link', methods=['POST'])
def save_link():
    """保存链接到飞书多维表格"""
    try:
        data = request.get_json()
        url = data.get('url', '')
        title = data.get('title', '')
        
        if not url:
            return jsonify({'success': False, 'message': 'URL不能为空'}), 400
        
        token = get_feishu_token()
        if not token:
            return jsonify({'success': False, 'message': '无法获取飞书访问令牌'}), 500
        
        # 获取表格字段信息，找到"链接"字段
        fields_url = f"https://open.feishu.cn/open-apis/bitable/v1/apps/{Config.BASE_ID}/tables/{Config.TABLE_ID}/fields"
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=utf-8"
        }
        
        fields_response = requests.get(fields_url, headers=headers)
        if fields_response.status_code != 200:
            return jsonify({'success': False, 'message': '无法获取表格字段信息'}), 500
        
        fields_data = fields_response.json()
        if fields_data.get("code") != 0:
            return jsonify({'success': False, 'message': fields_data.get("msg", "获取字段失败")}), 500
        
        # 查找"链接"字段和"标题"字段
        link_field_id = None
        link_field_name = None
        link_field_type = None
        title_field_id = None
        title_field_name = None
        
        all_fields = []
        for field in fields_data.get("data", {}).get("items", []):
            field_name = field.get("field_name", "")
            field_id = field.get("field_id", "")
            field_type = field.get("type", "")
            
            all_fields.append(f"{field_name}(类型:{field_type})")
            
            # 查找链接字段（支持多种命名）
            if any(keyword in field_name for keyword in ["链接", "link", "url", "URL", "网址"]):
                link_field_id = field_id
                link_field_name = field_name
                link_field_type = field_type
            
            # 查找标题字段
            if any(keyword in field_name for keyword in ["标题", "title", "Title"]):
                title_field_id = field_id
                title_field_name = field_name
        
        if not link_field_id:
            return jsonify({
                'success': False, 
                'message': f'未找到"链接"字段。当前表格字段：{", ".join(all_fields[:10])}。请确保表格中有链接字段（字段名可包含：链接、link、url）'
            }), 400
        
        # 创建新记录
        create_url = f"https://open.feishu.cn/open-apis/bitable/v1/apps/{Config.BASE_ID}/tables/{Config.TABLE_ID}/records"
        
        # 根据字段「名称」构建数据（飞书创建记录使用字段名称做 key）
        record_data = {
            "fields": {}
        }
        
        # 处理链接字段：用字段「名称」作为 key
        # 字段类型：1=文本, 15=URL, 17=多行文本
        if link_field_name:
            if link_field_type == 15:  # URL 类型
                # URL 字段使用对象格式，包含链接和显示文本
                record_data["fields"][link_field_name] = {
                    "link": url,
                    "text": (title[:50] if title else url[:50])
                }
            else:
                # 文本、多行文本等类型直接写入字符串
                record_data["fields"][link_field_name] = url
        
        # 如果有标题字段且提供了标题，也添加标题（同样使用字段名称）
        if title_field_name and title:
            record_data["fields"][title_field_name] = title
        
        create_response = requests.post(create_url, headers=headers, json=record_data)
        
        if create_response.status_code == 200:
            result = create_response.json()
            if result.get("code") == 0:
                # 清除缓存，使新数据立即可见
                if "table_records" in _cache:
                    del _cache["table_records"]
                return jsonify({
                    'success': True, 
                    'message': '链接已成功保存到飞书表格',
                    'record_id': result.get("data", {}).get("record", {}).get("record_id")
                })
            else:
                # 更详细的错误信息
                error_msg = result.get("msg", "保存失败")
                error_code = result.get("code", "")
                error_data = result.get("data", {})
                
                # 如果是字段相关错误，提供更详细的提示
                if "field" in error_msg.lower() or "FieldNameNotFound" in error_msg:
                    return jsonify({
                        'success': False, 
                        'message': f'字段错误：{error_msg}。使用的字段：{link_field_name}(ID:{link_field_id}, 类型:{link_field_type})。请检查字段是否存在且类型正确。',
                        'debug_info': {
                            'link_field_id': link_field_id,
                            'link_field_name': link_field_name,
                            'link_field_type': link_field_type,
                            'all_fields': all_fields[:5]
                        }
                    }), 500
                
                return jsonify({
                    'success': False, 
                    'message': f'保存失败：{error_msg} (错误代码: {error_code})'
                }), 500
        else:
            # 处理非 200 状态码
            try:
                error_result = create_response.json()
                error_msg = error_result.get("msg", "保存失败")
            except:
                error_msg = f"HTTP {create_response.status_code}"
            
            return jsonify({
                'success': False, 
                'message': f'保存失败：{error_msg}'
            }), 500
            
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        # 在开发模式下返回详细错误，生产环境可以简化
        return jsonify({
            'success': False, 
            'message': f'服务器错误: {str(e)}'
        }), 500


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)

