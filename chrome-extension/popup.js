// 获取当前活动标签页信息
async function getCurrentTab() {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    return tab;
}

// 显示消息
function showMessage(text, type = 'success') {
    const messageEl = document.getElementById('message');
    messageEl.textContent = text;
    messageEl.className = `message ${type}`;
    
    setTimeout(() => {
        messageEl.className = 'message';
        messageEl.textContent = '';
    }, 3000);
}

// 获取服务器地址
function getServerUrl() {
    return new Promise((resolve) => {
        chrome.storage.local.get(['serverUrl'], (result) => {
            resolve(result.serverUrl || 'http://localhost:5001');
        });
    });
}

// 保存服务器地址
function saveServerUrl(url) {
    chrome.storage.local.set({ serverUrl: url });
}

// 保存链接到飞书
async function saveLink() {
    const saveButton = document.getElementById('saveButton');
    const loader = document.getElementById('loader');
    const buttonText = saveButton.querySelector('.button-text');
    
    try {
        // 禁用按钮并显示加载状态
        saveButton.disabled = true;
        loader.style.display = 'inline';
        buttonText.textContent = '保存中...';
        
        // 获取当前标签页
        const tab = await getCurrentTab();
        const url = tab.url;
        const title = tab.title;
        
        // 获取服务器地址
        const serverUrl = await getServerUrl();
        
        // 发送请求到后端
        const response = await fetch(`${serverUrl}/api/save-link`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                url: url,
                title: title
            })
        });
        
        const data = await response.json();
        
        if (data.success) {
            showMessage('✅ ' + data.message, 'success');
        } else {
            showMessage('❌ ' + data.message, 'error');
        }
    } catch (error) {
        console.error('Error:', error);
        showMessage('❌ 保存失败: ' + error.message, 'error');
    } finally {
        // 恢复按钮状态
        saveButton.disabled = false;
        loader.style.display = 'none';
        buttonText.textContent = '保存到飞书表格';
    }
}

// 初始化
async function init() {
    // 获取当前标签页信息
    const tab = await getCurrentTab();
    document.getElementById('pageTitle').textContent = tab.title || '无标题';
    document.getElementById('pageUrl').textContent = tab.url || '无链接';
    
    // 加载保存的服务器地址
    const serverUrl = await getServerUrl();
    document.getElementById('serverUrl').value = serverUrl;
    
    // 绑定保存按钮事件
    document.getElementById('saveButton').addEventListener('click', saveLink);
    
    // 绑定配置保存事件
    document.getElementById('saveConfig').addEventListener('click', () => {
        const url = document.getElementById('serverUrl').value.trim();
        if (url) {
            saveServerUrl(url);
            showMessage('配置已保存', 'success');
        } else {
            showMessage('请输入有效的服务器地址', 'error');
        }
    });
}

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', init);

