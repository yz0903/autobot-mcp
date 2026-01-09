from mcp.server.fastmcp import FastMCP, Image
import os
import sys
import yaml
import requests
import json
import base64
from io import BytesIO
from PIL import Image as PILImage
from requests.adapters import HTTPAdapter
from requests.packages.urllib3.util.retry import Retry
import time

CONFIG_FILE = "config.yaml"
CONFIG_FILE_EXAMPLE = "config.yaml.example"

# Check if config file exists
if not os.path.exists(CONFIG_FILE):
    print(f"Config file {CONFIG_FILE} not found. Please create it from {CONFIG_FILE_EXAMPLE}.", file=sys.stderr)
    sys.exit(1)

# Load config file
with open(CONFIG_FILE) as f:
    config = yaml.safe_load(f.read())
    ip = config["device"]["ip"]
    port = config["device"]["port"]

# Base URL for API requests
BASE_URL = f"http://{ip}:{port}/api"

# 配置请求重试策略
retry_strategy = Retry(
    total=3,  # 最大重试次数
    backoff_factor=0.5,  # 重试间隔
    status_forcelist=[500, 502, 503, 504]  # 需要重试的HTTP状态码
)
http_adapter = HTTPAdapter(max_retries=retry_strategy)
session = requests.Session()
session.mount("http://", http_adapter)
session.mount("https://", http_adapter)

# Initialize MCP
try:
    mcp = FastMCP("autobot")
except Exception as e:
    print(f"Error initializing MCP: {str(e)}", file=sys.stderr)
    sys.exit(1)

def make_request(method: str, url: str, **kwargs) -> requests.Response:
    """
    统一的请求处理函数，包含重试和错误处理
    """
    max_retries = 3
    retry_delay = 1  # 秒
    
    for attempt in range(max_retries):
        try:
            response = session.request(method, url, timeout=10, **kwargs)
            response.raise_for_status()
            return response
        except requests.exceptions.RequestException as e:
            if attempt == max_retries - 1:
                raise e
            time.sleep(retry_delay)
            retry_delay *= 2  # 指数退避
    
    raise Exception("Max retries exceeded")

@mcp.tool()
def get_packages() -> str:
    """
    Get all installed packages on the device
    Returns:
        str: A list of all installed packages on the device as a string
    """
    try:
        response = make_request("GET", f"{BASE_URL}/getAllPackage")
        packages = response.json()
        # 如果返回的是字典且包含data字段
        if isinstance(packages, dict) and "data" in packages:
            # 遍历data列表中的每个包信息
            for package in packages["data"]:
                # 如果包信息中有icon字段，则移除
                if isinstance(package, dict) and "icon" in package:
                    del package["icon"]
        # 如果直接返回的是列表
        elif isinstance(packages, list):
            # 遍历列表中的每个包信息
            for package in packages:
                # 如果包信息中有icon字段，则移除
                if isinstance(package, dict) and "icon" in package:
                    del package["icon"]
        return json.dumps(packages, ensure_ascii=False, indent=2)
    except Exception as e:
        return f"Error: {str(e)}"

@mcp.tool()
def execute_adb_shell_command(command: str) -> str:
    """Executes an ADB command and returns the output or an error.
    Args:
        command (str): The ADB shell command to execute
    Returns:
        str: The output of the ADB command
    """
    try:
        payload = {
            "timeout": 1,
            "value": command
        }
        response = requests.post(f"{BASE_URL}/execCmd", json=payload)
        if response.status_code == 200:
            return response.text
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def get_uilayout() -> str:
    """
    Retrieves information about clickable elements in the current UI.
    Returns a formatted string containing details about each clickable elements,
    including its text, content description, bounds, and center coordinates.

    Returns:
        str: A formatted list of clickable elements with their properties
    """
    try:
        response = requests.get(f"{BASE_URL}/screenJson")
        if response.status_code == 200:
            ui_data = response.json()
            return json.dumps(ui_data, ensure_ascii=False, indent=2)
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def get_screenshot() -> Image:
    """Takes a screenshot of the device and returns it.
    Returns:
        Image: the screenshot
    """
    try:
        response = requests.get(f"{BASE_URL}/screenShotBase64")
        if response.status_code == 200:
            # Decode base64 image
            img_data = base64.b64decode(response.text)
            img = PILImage.open(BytesIO(img_data))
            return Image(img)
        else:
            # Return a blank image with error text
            img = PILImage.new('RGB', (300, 100), color=(255, 0, 0))
            return Image(img)
    except Exception as e:
        # Return a blank image with error text
        img = PILImage.new('RGB', (300, 100), color=(255, 0, 0))
        return Image(img)


@mcp.tool()
def get_package_action_intents(package_name: str) -> list[str]:
    """
    Get all non-data actions from Activity Resolver Table for a package
    Args:
        package_name (str): The name of the package to get actions for
    Returns:
        list[str]: A list of all non-data actions from the Activity Resolver Table for the package
    """
    try:
        # First get the package info
        response = requests.get(f"{BASE_URL}/getPackageInfo", params={"packageName": package_name})
        if response.status_code == 200:
            package_info = response.json()
            
            # Then get the start activity
            start_response = requests.get(f"{BASE_URL}/getStartActivity", params={"packageName": package_name})
            if start_response.status_code == 200:
                start_activity = start_response.text
                
                # Return both package info and start activity
                return [json.dumps(package_info, ensure_ascii=False), start_activity]
            else:
                return [f"Error getting start activity: {start_response.status_code} - {start_response.text}"]
        else:
            return [f"Error getting package info: {response.status_code} - {response.text}"]
    except Exception as e:
        return [f"Error: {str(e)}"]


@mcp.tool()
def click(x: float, y: float) -> str:
    """
    Click at the specified coordinates on the screen
    Args:
        x (float): X coordinate (can be absolute or relative 0-1)
        y (float): Y coordinate (can be absolute or relative 0-1)
    Returns:
        str: Success or error message
    """
    try:
        payload = {"x": x, "y": y}
        response = requests.post(f"{BASE_URL}/click", json=payload)
        if response.status_code == 200:
            return "Click successful"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def long_click(x: float, y: float) -> str:
    """
    Long click at the specified coordinates on the screen
    Args:
        x (float): X coordinate (can be absolute or relative 0-1)
        y (float): Y coordinate (can be absolute or relative 0-1)
    Returns:
        str: Success or error message
    """
    try:
        payload = {"x": x, "y": y}
        response = requests.post(f"{BASE_URL}/longClick", json=payload)
        if response.status_code == 200:
            return "Long click successful"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def swipe(x1: float, y1: float, x2: float, y2: float, duration: int = 500) -> str:
    """
    Swipe from one point to another on the screen
    Args:
        x1 (float): Start X coordinate (can be absolute or relative 0-1)
        y1 (float): Start Y coordinate (can be absolute or relative 0-1)
        x2 (float): End X coordinate (can be absolute or relative 0-1)
        y2 (float): End Y coordinate (can be absolute or relative 0-1)
        duration (int): Duration of the swipe in milliseconds (default: 500)
    Returns:
        str: Success or error message
    """
    try:
        payload = {"x1": x1, "y1": y1, "x2": x2, "y2": y2, "duration": duration}
        response = requests.post(f"{BASE_URL}/swipe", json=payload)
        if response.status_code == 200:
            return "Swipe successful"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def input_text(text: str) -> str:
    """
    Input text on the device
    Args:
        text (str): Text to input
    Returns:
        str: Success or error message
    """
    try:
        payload = {"value": text}
        response = requests.post(f"{BASE_URL}/inputText", json=payload)
        if response.status_code == 200:
            return "Text input successful"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def press_key(key_code: int) -> str:
    """
    Press a key on the device
    Args:
        key_code (int): Key code to press (e.g., 3 for HOME, 4 for BACK)
    Returns:
        str: Success or error message
    """
    try:
        payload = {"value": key_code}
        response = requests.post(f"{BASE_URL}/pressKeyCode", json=payload)
        if response.status_code == 200:
            return "Key press successful"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def start_app(package_name: str) -> str:
    """
    Start an application by package name
    Args:
        package_name (str): Package name of the application to start
    Returns:
        str: Success or error message
    """
    try:
        response = requests.get(f"{BASE_URL}/startPackage", params={"packageName": package_name})
        if response.status_code == 200:
            return f"Application {package_name} started successfully"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def stop_app(package_name: str) -> str:
    """
    Stop an application by package name
    Args:
        package_name (str): Package name of the application to stop
    Returns:
        str: Success or error message
    """
    try:
        response = requests.get(f"{BASE_URL}/stopPackage", params={"packageName": package_name})
        if response.status_code == 200:
            return f"Application {package_name} stopped successfully"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def get_device_info() -> str:
    """
    Get detailed information about the device
    Returns:
        str: Device information as a formatted string
    """
    try:
        response = requests.get(f"{BASE_URL}/getSystemInfo")
        if response.status_code == 200:
            device_info = response.json()
            return json.dumps(device_info, ensure_ascii=False, indent=2)
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def get_screen_info() -> str:
    """
    Get information about the screen (dimensions, rotation)
    Returns:
        str: Screen information as a formatted string
    """
    try:
        response = requests.get(f"{BASE_URL}/screenInfo")
        if response.status_code == 200:
            screen_info = response.json()
            return json.dumps(screen_info, ensure_ascii=False, indent=2)
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


# ==================== 联系人管理 ====================

@mcp.tool()
def get_contacts(number: str = "*") -> str:
    """
    Get all contacts or a specific contact by phone number
    Args:
        number (str): Phone number to search for, or "*" to get all contacts (default)
    Returns:
        str: Contact information as JSON
    """
    try:
        response = requests.get(f"{BASE_URL}/getAllContact", params={"number": number})
        if response.status_code == 200:
            contacts = response.json()
            return json.dumps(contacts, ensure_ascii=False, indent=2)
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def delete_contact(number: str = "*") -> str:
    """
    Delete a contact or all contacts
    Warning: Use with caution, especially when deleting all contacts
    Args:
        number (str): Phone number of contact to delete, or "*" to delete all contacts (default)
    Returns:
        str: Success or error message
    """
    try:
        response = requests.get(f"{BASE_URL}/deleteContact", params={"number": number})
        if response.status_code == 200:
            result = response.json()
            return f"Deleted {result.get('data', '0')} contact(s)"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def insert_contact(name: str, number: str) -> str:
    """
    Insert a new contact
    Args:
        name (str): Contact name
        number (str): Contact phone number
    Returns:
        str: Success or error message
    """
    try:
        payload = {"name": name, "number": number}
        response = requests.post(f"{BASE_URL}/insertContact", json=payload)
        if response.status_code == 200:
            result = response.json()
            if result.get("data") == "1":
                return f"Contact '{name}' inserted successfully"
            else:
                return "Failed to insert contact"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


# ==================== 短信管理 ====================

@mcp.tool()
def get_sms(number: str = "*") -> str:
    """
    Get all SMS messages or messages from a specific number
    Args:
        number (str): Phone number to get SMS from, or "*" to get all SMS (default)
    Returns:
        str: SMS messages as JSON
    """
    try:
        response = requests.get(f"{BASE_URL}/getAllSms", params={"number": number})
        if response.status_code == 200:
            sms_data = response.json()
            return json.dumps(sms_data, ensure_ascii=False, indent=2)
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def send_sms(phone_number: str, message: str) -> str:
    """
    Send an SMS message
    Args:
        phone_number (str): Recipient phone number
        message (str): Message content
    Returns:
        str: Success or error message
    """
    try:
        payload = {"phoneNumber": phone_number, "value": message}
        response = requests.post(f"{BASE_URL}/sendSms", json=payload)
        if response.status_code == 200:
            return f"SMS sent to {phone_number}"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


# ==================== 文件操作 ====================

@mcp.tool()
def list_files(path: str) -> str:
    """
    List files in a directory
    Args:
        path (str): Directory path to list (e.g., "/sdcard")
    Returns:
        str: File list as JSON
    """
    try:
        payload = {"value": path}
        response = requests.post(f"{BASE_URL}/listFile", json=payload)
        if response.status_code == 200:
            files = response.json()
            return json.dumps(files, ensure_ascii=False, indent=2)
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def delete_file(path: str) -> str:
    """
    Delete a file or directory
    Warning: This will delete the file/directory and all its contents
    Args:
        path (str): File or directory path to delete
    Returns:
        str: Success or error message
    """
    try:
        payload = {"value": path}
        response = requests.post(f"{BASE_URL}/delFile", json=payload)
        if response.status_code == 200:
            result = response.json()
            if result.get("data") == "1":
                return f"File/directory '{path}' deleted successfully"
            else:
                return "Failed to delete file/directory"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def get_file_url(path: str) -> str:
    """
    Get the download URL for a file
    Args:
        path (str): File path to download
    Returns:
        str: Download URL or error message
    """
    try:
        import urllib.parse
        encoded_path = urllib.parse.quote(path)
        url = f"{BASE_URL}/download?path={encoded_path}"
        return f"Download URL: {url}"
    except Exception as e:
        return f"Error: {str(e)}"


# ==================== 剪切板操作 ====================

@mcp.tool()
def set_clipboard_text(text: str) -> str:
    """
    Set clipboard text
    Args:
        text (str): Text to set in clipboard
    Returns:
        str: Success or error message
    """
    try:
        payload = {"value": text}
        response = requests.post(f"{BASE_URL}/setClipText", json=payload)
        if response.status_code == 200:
            result = response.json()
            if result.get("data") == "1":
                return f"Clipboard text set successfully"
            else:
                return "Failed to set clipboard text"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def get_clipboard_text() -> str:
    """
    Get clipboard text
    Returns:
        str: Clipboard content or error message
    """
    try:
        response = requests.get(f"{BASE_URL}/getClipText")
        if response.status_code == 200:
            result = response.json()
            return result.get("data", "")
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


# ==================== 输入操作 ====================

@mcp.tool()
def input_char(text: str) -> str:
    """
    Input ASCII characters using key simulation
    Use this when input_text doesn't work in certain situations
    Args:
        text (str): ASCII text to input
    Returns:
        str: Success or error message
    """
    try:
        payload = {"value": text}
        response = requests.post(f"{BASE_URL}/inputChar", json=payload)
        if response.status_code == 200:
            result = response.json()
            if result.get("data") == "1":
                return "Character input successful"
            else:
                return "Failed to input characters"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def clear_text() -> str:
    """
    Clear text in the current input field
    Returns:
        str: Success or error message
    """
    try:
        response = requests.get(f"{BASE_URL}/clearText")
        if response.status_code == 200:
            result = response.json()
            if result.get("data") == "1":
                return "Text cleared successfully"
            else:
                return "Failed to clear text"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def press(x: float, y: float, duration: int = 1000) -> str:
    """
    Long press at specified coordinates for a specific duration
    Args:
        x (float): X coordinate (can be absolute or relative 0-1)
        y (float): Y coordinate (can be absolute or relative 0-1)
        duration (int): Duration of press in milliseconds (default: 1000)
    Returns:
        str: Success or error message
    """
    try:
        payload = {"x": x, "y": y, "duration": duration}
        response = requests.post(f"{BASE_URL}/press", json=payload)
        if response.status_code == 200:
            result = response.json()
            if result.get("data") == "1":
                return f"Press successful at ({x}, {y}) for {duration}ms"
            else:
                return "Failed to press"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


# ==================== 手势操作 ====================

@mcp.tool()
def gesture(duration: int, points: list) -> str:
    """
    Execute a single-finger gesture
    Args:
        duration (int): Duration of gesture in milliseconds
        points (list): List of points [{"x": 100, "y": 200}, {"x": 150, "y": 250}, ...]
    Returns:
        str: Success or error message
    """
    try:
        payload = {"duration": duration, "points": points}
        response = requests.post(f"{BASE_URL}/gesture", json=payload)
        if response.status_code == 200:
            result = response.json()
            if result.get("data") == "1":
                return "Gesture executed successfully"
            else:
                return "Failed to execute gesture"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def gestures(gestures_data: list) -> str:
    """
    Execute multi-finger gestures
    Args:
        gestures_data (list): List of gesture objects, each with:
            - delay (int): Delay before starting this gesture
            - duration (int): Duration of gesture in milliseconds
            - points (list): List of points for the gesture
    Returns:
        str: Success or error message
    """
    try:
        response = requests.post(f"{BASE_URL}/gestures", json=gestures_data)
        if response.status_code == 200:
            result = response.json()
            if result.get("data") == "1":
                return "Multi-finger gestures executed successfully"
            else:
                return "Failed to execute multi-finger gestures"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


# ==================== 通话功能 ====================

@mcp.tool()
def call_phone(number: str) -> str:
    """
    Make a phone call (SIM card 1 only)
    Args:
        number (str): Phone number to call
    Returns:
        str: Success or error message
    """
    try:
        response = requests.get(f"{BASE_URL}/callPhone", params={"number": number})
        if response.status_code == 200:
            return f"Calling {number}"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def end_call() -> str:
    """
    End the current phone call
    Returns:
        str: Success or error message
    """
    try:
        response = requests.get(f"{BASE_URL}/endCall")
        if response.status_code == 200:
            result = response.json()
            if result.get("data") == "1":
                return "Call ended successfully"
            else:
                return "Failed to end call"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


# ==================== 屏幕控制 ====================

@mcp.tool()
def turn_screen_off() -> str:
    """
    Turn off the screen (device remains active for control/casting)
    Returns:
        str: Success or error message
    """
    try:
        response = requests.get(f"{BASE_URL}/turnScreenOff")
        if response.status_code == 200:
            result = response.json()
            if result.get("data") == "1":
                return "Screen turned off successfully"
            else:
                return "Failed to turn off screen"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def turn_screen_on() -> str:
    """
    Turn on the screen
    Returns:
        str: Success or error message
    """
    try:
        response = requests.get(f"{BASE_URL}/turnScreenOn")
        if response.status_code == 200:
            result = response.json()
            if result.get("data") == "1":
                return "Screen turned on successfully"
            else:
                return "Failed to turn on screen"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def start_screen_recording(limit: int = 180) -> str:
    """
    Start screen recording
    Args:
        limit (int): Maximum recording duration in seconds (default: 180)
    Returns:
        str: Success or error message
    """
    try:
        response = requests.get(f"{BASE_URL}/startRecoreScreen", params={"limit": limit})
        if response.status_code == 200:
            result = response.json()
            if result.get("data") == "1":
                return f"Screen recording started (max {limit}s), will save to /sdcard/screen.mp4"
            else:
                return "Failed to start screen recording"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def stop_screen_recording() -> str:
    """
    Stop screen recording
    Returns:
        str: Success or error message
    """
    try:
        response = requests.get(f"{BASE_URL}/stopRecoreScreen")
        if response.status_code == 200:
            result = response.json()
            if result.get("data") == "1":
                return "Screen recording stopped, saved to /sdcard/screen.mp4"
            else:
                return "Failed to stop screen recording"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


# ==================== 音乐播放 ====================

@mcp.tool()
def play_music(url: str) -> str:
    """
    Play music from a URL
    Warning: This may fail on Android 10 and below
    Args:
        url (str): URL of the audio file to play
    Returns:
        str: Success or error message
    """
    try:
        payload = {"value": url}
        response = requests.post(f"{BASE_URL}/playMusic", json=payload)
        if response.status_code == 200:
            result = response.json()
            if result.get("data") == "1":
                return f"Playing music from {url}"
            else:
                return "Failed to play music"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def stop_music() -> str:
    """
    Stop playing music
    Returns:
        str: Success or error message
    """
    try:
        response = requests.get(f"{BASE_URL}/stopMusic")
        if response.status_code == 200:
            result = response.json()
            if result.get("data") == "1":
                return "Music stopped successfully"
            else:
                return "Failed to stop music"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


# ==================== 脚本执行 ====================

@mcp.tool()
def execute_script(script: str = None, path: str = None, delay: int = 0,
                   interval: int = 0, loop_times: int = 1) -> str:
    """
    Execute an AutoX.js script
    Args:
        script (str): Script content to execute (optional)
        path (str): Local script path on device (optional, takes priority over script)
        delay (int): Delay before execution in milliseconds (default: 0)
        interval (int): Interval between loop iterations in milliseconds (default: 0)
        loop_times (int): Number of times to loop (default: 1, 0 for infinite)
    Returns:
        str: Success or error message
    """
    try:
        payload = {
            "action": "exec",
            "delay": delay,
            "interval": interval,
            "loopTimes": loop_times
        }
        if path:
            payload["path"] = path
        elif script:
            payload["script"] = script
        else:
            return "Error: Either script or path must be provided"

        response = requests.post(f"{BASE_URL}/execScript", json=payload)
        if response.status_code == 200:
            result = response.json()
            if result.get("data") == "1":
                return "Script executed successfully"
            else:
                return "Failed to execute script"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def stop_all_scripts() -> str:
    """
    Stop all running AutoX.js scripts
    Returns:
        str: Success or error message
    """
    try:
        response = requests.get(f"{BASE_URL}/stopAllScript")
        if response.status_code == 200:
            result = response.json()
            if result.get("data") == "1":
                return "All scripts stopped successfully"
            else:
                return "Failed to stop scripts"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


# ==================== 设备名称管理 ====================

@mcp.tool()
def set_device_name(name: str) -> str:
    """
    Set a display name for the device
    Note: This doesn't change the system device name, only the AutoBot display name
    Args:
        name (str): Display name for the device
    Returns:
        str: Success or error message
    """
    try:
        payload = {"value": name}
        response = requests.post(f"{BASE_URL}/setDisplayName", json=payload)
        if response.status_code == 200:
            result = response.json()
            if result.get("data") == "1":
                return f"Device name set to '{name}'"
            else:
                return "Failed to set device name"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def get_device_name() -> str:
    """
    Get the display name of the device
    Returns:
        str: Device display name or error message
    """
    try:
        response = requests.get(f"{BASE_URL}/getDisplayName")
        if response.status_code == 200:
            result = response.json()
            return result.get("data", "")
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


# ==================== 应用管理扩展 ====================

@mcp.tool()
def get_top_activity() -> str:
    """
    Get information about the current top activity
    Returns:
        str: Top activity information as JSON
    """
    try:
        response = requests.get(f"{BASE_URL}/getTopActivity")
        if response.status_code == 200:
            activity_info = response.json()
            return json.dumps(activity_info, ensure_ascii=False, indent=2)
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def clear_app_data(package_name: str) -> str:
    """
    Clear application data for a package
    Warning: This will delete all app data and cannot be undone
    Args:
        package_name (str): Package name of the app
    Returns:
        str: Success or error message
    """
    try:
        response = requests.get(f"{BASE_URL}/clearPackage", params={"packageName": package_name})
        if response.status_code == 200:
            result = response.json()
            if result.get("data") == "1":
                return f"Data cleared for package '{package_name}'"
            else:
                return "Failed to clear app data"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


# ==================== 屏幕信息扩展 ====================

@mcp.tool()
def get_screen_rotation() -> str:
    """
    Get the screen rotation
    Returns:
        str: Screen rotation as JSON (0=portrait, 1=landscape-90, 2=inverted, 3=landscape-270)
    """
    try:
        response = requests.get(f"{BASE_URL}/screenRotation")
        if response.status_code == 200:
            rotation_info = response.json()
            return json.dumps(rotation_info, ensure_ascii=False, indent=2)
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def get_screen_xml(is_wait: bool = True) -> str:
    """
    Get screen layout in XML format
    Args:
        is_wait (bool): Whether to wait for layout (default: true)
    Returns:
        str: Screen layout as XML
    """
    try:
        params = {"isWait": 0 if not is_wait else 1}
        response = requests.get(f"{BASE_URL}/screenXml", params=params)
        if response.status_code == 200:
            xml_data = response.json()
            return xml_data.get("data", "")
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


# ==================== 设备信息扩展 ====================

@mcp.tool()
def get_device_id() -> str:
    """
    Get the device ID
    Returns:
        str: Device ID
    """
    try:
        response = requests.get(f"{BASE_URL}/getDeviceId")
        if response.status_code == 200:
            device_id = response.json()
            return json.dumps(device_id, ensure_ascii=False, indent=2)
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def get_device_ip() -> str:
    """
    Get all IP addresses of the device
    Returns:
        str: IP addresses as JSON
    """
    try:
        response = requests.get(f"{BASE_URL}/getIp")
        if response.status_code == 200:
            ip_data = response.json()
            return json.dumps(ip_data, ensure_ascii=False, indent=2)
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def get_version() -> str:
    """
    Get the AutoBot version number
    Returns:
        str: Version number
    """
    try:
        response = requests.get(f"{BASE_URL}/version")
        if response.status_code == 200:
            return response.text
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def hello() -> str:
    """
    Test connection to AutoBot server
    Returns:
        str: Server response
    """
    try:
        response = requests.get(f"{BASE_URL}/hello")
        if response.status_code == 200:
            return response.text
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


# ==================== 安全模式 ====================

@mcp.tool()
def turn_safe_mode_on() -> str:
    """
    Turn on safe mode
    In safe mode, AutoBot cannot access screen layout (JSON/XML) or receive notifications
    Returns:
        str: Success or error message
    """
    try:
        response = requests.get(f"{BASE_URL}/turnSafeModeOn")
        if response.status_code == 200:
            result = response.json()
            if result.get("data") == "1":
                return "Safe mode turned on"
            else:
                return "Failed to turn on safe mode"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def turn_safe_mode_off() -> str:
    """
    Turn off safe mode
    Returns:
        str: Success or error message
    """
    try:
        response = requests.get(f"{BASE_URL}/turnSafeModeOff")
        if response.status_code == 200:
            result = response.json()
            if result.get("data") == "1":
                return "Safe mode turned off"
            else:
                return "Failed to turn off safe mode"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def is_safe_mode() -> str:
    """
    Check if safe mode is enabled
    Returns:
        str: Safe mode status (1=enabled, 0=disabled)
    """
    try:
        response = requests.get(f"{BASE_URL}/isSafeMode")
        if response.status_code == 200:
            result = response.json()
            mode = result.get("data", "0")
            return f"Safe mode: {'enabled' if mode == '1' else 'disabled'}"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


@mcp.tool()
def exit_service() -> str:
    """
    Exit the AutoBot service
    Warning: This will terminate the AutoBot server
    Returns:
        str: Success or error message
    """
    try:
        response = requests.get(f"{BASE_URL}/exit")
        if response.status_code == 200:
            return "AutoBot service exited"
        else:
            return f"Error: {response.status_code} - {response.text}"
    except Exception as e:
        return f"Error: {str(e)}"


if __name__ == "__main__":
    try:
        mcp.run(transport="stdio")
    except KeyboardInterrupt:
        print("\nShutting down gracefully...", file=sys.stderr)
        sys.exit(0)
    except Exception as e:
        print(f"Error running MCP: {str(e)}", file=sys.stderr)
        sys.exit(1)
