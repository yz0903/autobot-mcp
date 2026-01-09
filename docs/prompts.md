# 设备亮屏和解锁检查提示

在执行设备操作前，需确保设备处于亮屏且已解锁状态：

1. 检查屏幕状态：`dumpsys display | grep "mState"`（ON=亮屏，OFF=息屏）
2. 检查唤醒状态：`dumpsys power | grep "mWakefulness"`（Awake=已唤醒，Asleep=休眠）
3. 如需亮屏：`input keyevent 26`（电源键）
4. 等待1-2秒让屏幕完全亮起
5. 如需解锁：`input swipe 300 1000 300 200`（上滑解锁，坐标可调）

## 检查屏幕状态

首先，我们需要检查屏幕是否处于亮屏状态。可以使用以下几种方法：

1. 检查屏幕状态：
```bash
dumpsys display | grep "mState"
```
可能的状态值：
- mState=ON：屏幕已开启
- mState=OFF：屏幕已关闭
- mState=AUTO_BRIGHTNESS_DISABLED：自动亮度已禁用

2. 检查设备唤醒状态：
```bash
dumpsys power | grep "mWakefulness"
```
可能的状态值：
- mWakefulness=Awake：设备已唤醒
- mWakefulness=Asleep：设备休眠
- mWakefulness=Dozing：设备处于打盹状态（低功耗模式）

## 亮屏操作

如果检测到以下任一状态，需要执行亮屏操作：
- mState=OFF
- mWakefulness=Asleep
- mWakefulness=Dozing

亮屏步骤：

1. 按电源键亮屏：
```bash
input keyevent 26
```

2. 等待屏幕完全亮起（建议等待1-2秒）

3. 如果有锁屏，需要解锁：
```bash
input keyevent 82  # MENU键，某些设备可以唤醒屏幕
input swipe 300 1000 300 200  # 上滑解锁（坐标根据实际设备调整）
```

## 完整的亮屏检查和处理流程

```python
def ensure_screen_on():
    # 检查屏幕状态
    display_state = execute_adb_shell_command("dumpsys display | grep 'mState'")
    power_state = execute_adb_shell_command("dumpsys power | grep 'mWakefulness'")
    
    # 判断是否需要亮屏
    needs_wake_up = (
        "mState=OFF" in display_state or 
        "mWakefulness=Asleep" in power_state or 
        "mWakefulness=Dozing" in power_state
    )
    
    if needs_wake_up:
        # 按电源键亮屏
        execute_adb_shell_command("input keyevent 26")
        time.sleep(1)  # 等待屏幕亮起
        
        # 检查是否需要解锁
        if "mDreamingLockscreen=true" in execute_adb_shell_command("dumpsys power"):
            # 尝试解锁（根据实际设备调整）
            execute_adb_shell_command("input keyevent 82")
            time.sleep(0.5)
            execute_adb_shell_command("input swipe 300 1000 300 200")
            time.sleep(1)
    
    # 再次验证屏幕状态
    display_state = execute_adb_shell_command("dumpsys display | grep 'mState'")
    power_state = execute_adb_shell_command("dumpsys power | grep 'mWakefulness'")
    
    return ("mState=ON" in display_state or 
            "mWakefulness=Awake" in power_state)

## 使用建议

在执行任何设备操作（如启动应用、点击等）之前，都应该先调用亮屏检查函数：

```python
# 示例：启动应用前确保屏幕亮起
if ensure_screen_on():
    start_app("com.example.app")
else:
    print("无法确保屏幕处于亮屏状态")
```

## 注意事项

1. 不同Android版本和设备厂商可能有不同的电源管理机制，需要适当调整检查命令
2. 某些设备可能有自定义的锁屏机制，需要根据实际情况调整解锁方式
3. 建议在执行重要操作前都进行屏幕状态检查
4. 如果设备有特殊的省电模式或限制，可能需要额外的处理步骤
5. 在循环操作中，建议定期检查屏幕状态，防止设备自动息屏
6. 某些设备可能需要root权限才能获取完整的电源状态信息
7. 建议在执行亮屏操作后添加适当的延时，确保屏幕和系统完全就绪
