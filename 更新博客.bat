@echo off
setlocal
cd /d "%~dp0"

echo === 同步歌曲 + 提交并推送博客更新 ===
echo.

echo [1/6] 检查 GitHub 连接，走 Watt Toolkit 加速...
git -c http.lowSpeedLimit=1000 -c http.lowSpeedTime=15 ls-remote --heads origin >nul 2>nul
if errorlevel 1 goto nogithub

echo [2/6] 检查 Python...
set "PY=python"
python -c "import sys" >nul 2>nul
if errorlevel 1 set "PY=py -3"
%PY% -c "import sys" >nul 2>nul
if errorlevel 1 goto nopython

echo [3/6] 同步 D:\歌曲 到网站...
%PY% sync_music.py
if errorlevel 1 goto syncfail

echo [4/6] 添加并提交...
git add .
if errorlevel 1 goto addfail
git commit -m "update blog"
if errorlevel 1 goto nopin

echo [5/6] 锁定 CDN 版本...
%PY% pin_cdn.py
if errorlevel 1 goto pinfail
git add -- music/index.html
git commit -m "pin CDN version" >nul 2>nul
goto pushstep

:nopin
echo [提示] 没有新改动，跳过 CDN 锁定。

:pushstep
echo [6/6] 推送到 GitHub...
git push
if errorlevel 1 goto pushfail

echo.
echo === 完成，已推送到 GitHub ===
pause
exit /b 0

:nogithub
echo.
echo [错误] 连不上 GitHub。
echo   1. 打开 Watt Toolkit，也就是瓦特工具箱
echo   2. 在 网络加速 里勾选 GitHub，确认状态显示 已加速
echo   3. 再重新运行本脚本
echo.
pause
exit /b 1

:nopython
echo.
echo [错误] 没找到 Python，没法同步歌曲。
echo   先装一个：https://www.python.org/downloads/
echo   安装时记得勾选 Add python.exe to PATH。
echo.
pause
exit /b 1

:syncfail
echo.
echo [错误] 同步歌曲失败，请把上面的报错发给我。
pause
exit /b 1

:addfail
echo [错误] git add 失败，请把上面的报错发给我。
pause
exit /b 1

:pinfail
echo.
echo [错误] 更新 CDN 版本失败，把上面的报错发给我。
pause
exit /b 1

:pushfail
echo.
echo [错误] 推送失败，常见原因：
echo   1. Watt Toolkit 没开，或没勾选 GitHub
echo   2. SSL 证书不受信任：在 Watt Toolkit 设置里导出证书，然后执行
echo      git config --global http.sslCAInfo 证书路径
echo   3. 需要登录：用户名填 GitHub 用户名，密码填 PAT 个人访问令牌
echo.
pause
exit /b 1