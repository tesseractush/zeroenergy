import requests
import sys
import json
from datetime import datetime

class InstallationBotAPITester:
    def __init__(self, base_url="https://bookbot-install.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.session_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.quote_id = None

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        if headers is None:
            headers = {'Content-Type': 'application/json'}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=10)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    print(f"   Response: {json.dumps(response_data, indent=2)[:200]}...")
                    return True, response_data
                except:
                    return True, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"   Error: {error_data}")
                except:
                    print(f"   Error: {response.text}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_root_endpoint(self):
        """Test root API endpoint"""
        return self.run_test("Root API", "GET", "", 200)

    def test_timeline_endpoint(self):
        """Test timeline endpoint"""
        success, response = self.run_test("Timeline", "GET", "timeline", 200)
        if success and 'steps' in response:
            steps = response['steps']
            if len(steps) == 8:
                print(f"   ✅ Timeline has correct 8 steps")
                return True
            else:
                print(f"   ❌ Timeline has {len(steps)} steps, expected 8")
        return success

    def test_chat_message(self):
        """Test chat message endpoint"""
        success, response = self.run_test(
            "Chat Message - Initial",
            "POST",
            "chat/message",
            200,
            data={"message": "Hello"}
        )
        if success:
            self.session_id = response.get('session_id')
            print(f"   ✅ Session ID: {self.session_id}")
            return True
        return False

    def test_chat_service_selection(self):
        """Test service selection in chat"""
        if not self.session_id:
            print("❌ No session ID available")
            return False
            
        success, response = self.run_test(
            "Chat Message - Service Selection",
            "POST",
            "chat/message",
            200,
            data={
                "session_id": self.session_id,
                "message": "AC Installation"
            }
        )
        return success

    def test_chat_property_type(self):
        """Test property type selection"""
        if not self.session_id:
            print("❌ No session ID available")
            return False
            
        success, response = self.run_test(
            "Chat Message - Property Type",
            "POST",
            "chat/message",
            200,
            data={
                "session_id": self.session_id,
                "message": "Residential"
            }
        )
        return success

    def test_chat_requirements(self):
        """Test requirements gathering"""
        if not self.session_id:
            print("❌ No session ID available")
            return False
            
        success, response = self.run_test(
            "Chat Message - Requirements",
            "POST",
            "chat/message",
            200,
            data={
                "session_id": self.session_id,
                "message": "I need a 3-ton AC unit for a 2000 sq ft home"
            }
        )
        return success

    def test_chat_location(self):
        """Test location gathering"""
        if not self.session_id:
            print("❌ No session ID available")
            return False
            
        success, response = self.run_test(
            "Chat Message - Location",
            "POST",
            "chat/message",
            200,
            data={
                "session_id": self.session_id,
                "message": "123 Main Street, Austin, TX 78701"
            }
        )
        if success and response.get('quote'):
            self.quote_id = response['quote'].get('id')
            print(f"   ✅ Quote generated with ID: {self.quote_id}")
        return success

    def test_get_session(self):
        """Test getting session data"""
        if not self.session_id:
            print("❌ No session ID available")
            return False
            
        return self.run_test(
            "Get Session",
            "GET",
            f"chat/session/{self.session_id}",
            200
        )

    def test_get_quotes(self):
        """Test getting quotes for session"""
        if not self.session_id:
            print("❌ No session ID available")
            return False
            
        return self.run_test(
            "Get Quotes",
            "GET",
            f"quotes/{self.session_id}",
            200
        )

    def test_payment_creation(self):
        """Test payment session creation"""
        if not self.session_id or not self.quote_id:
            print("❌ No session ID or quote ID available")
            return False
            
        success, response = self.run_test(
            "Create Payment Session",
            "POST",
            "payment/create-session",
            200,
            data={
                "session_id": self.session_id,
                "quote_id": self.quote_id,
                "origin_url": "https://bookbot-install.preview.emergentagent.com"
            }
        )
        if success and 'url' in response:
            print(f"   ✅ Payment URL generated: {response['url'][:50]}...")
        return success

def main():
    print("🚀 Starting Installation Booking Chatbot API Tests")
    print("=" * 60)
    
    tester = InstallationBotAPITester()
    
    # Run tests in sequence
    tests = [
        tester.test_root_endpoint,
        tester.test_timeline_endpoint,
        tester.test_chat_message,
        tester.test_chat_service_selection,
        tester.test_chat_property_type,
        tester.test_chat_requirements,
        tester.test_chat_location,
        tester.test_get_session,
        tester.test_get_quotes,
        tester.test_payment_creation
    ]
    
    for test in tests:
        try:
            test()
        except Exception as e:
            print(f"❌ Test {test.__name__} failed with exception: {str(e)}")
    
    # Print results
    print("\n" + "=" * 60)
    print(f"📊 Tests Results: {tester.tests_passed}/{tester.tests_run} passed")
    success_rate = (tester.tests_passed / tester.tests_run * 100) if tester.tests_run > 0 else 0
    print(f"📈 Success Rate: {success_rate:.1f}%")
    
    if success_rate >= 80:
        print("🎉 Backend API tests mostly successful!")
        return 0
    else:
        print("⚠️  Backend API has significant issues")
        return 1

if __name__ == "__main__":
    sys.exit(main())