// 后台脚本
chrome.runtime.onInstalled.addListener(() => {
    console.log('飞书博客保存扩展已安装');
});

// 可以在这里添加其他后台任务
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
    if (request.action === 'saveLink') {
        // 处理保存链接的请求
        sendResponse({ success: true });
    }
    return true;
});

