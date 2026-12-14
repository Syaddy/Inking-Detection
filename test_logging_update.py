#!/usr/bin/env python3
"""
Quick test to verify the new session-based logging configuration.
This creates a test session and verifies that only relevant messages are logged.
"""

import os
import sys
import logging
import tempfile
from pathlib import Path

# Add the current directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import utils

def test_session_logging():
    """Test that session-based logging works correctly."""
    
    # Create a temporary directory for testing
    with tempfile.TemporaryDirectory() as tmpdir:
        session_dir = tmpdir
        
        print(f"Testing session logging in: {session_dir}")
        print("-" * 60)
        
        # Configure logging for the session
        utils.configure_logging(level=logging.DEBUG, session_dir=session_dir)
        
        # Log various messages - only some should be written to session.log
        logging.debug("This DEBUG message should NOT appear in session.log")
        logging.info("🟢 Session ready (TINK10) Mask: V, Part: V, Lot: VV, Session: " + session_dir)
        logging.warning("⚠️ This regular warning should NOT appear in session.log")
        logging.warning("🚨 Bad inking detected (intersect)")
        logging.error("This ERROR message should NOT appear in session.log")
        
        # Check if session.log was created and contains only relevant messages
        log_file = os.path.join(session_dir, "session.log")
        
        if os.path.exists(log_file):
            print(f"\n✅ session.log created successfully")
            print("-" * 60)
            print("Contents of session.log:")
            print("-" * 60)
            with open(log_file, 'r') as f:
                contents = f.read()
                print(contents if contents else "(empty)")
            print("-" * 60)
            
            # Verify the content
            if "Session ready" in contents and "Bad inking detected" in contents:
                print("✅ Both 'Session ready' and 'Bad inking detected' messages found")
            else:
                print("⚠️  Expected messages not found")
                
            if "DEBUG" in contents or "regular warning" in contents or "ERROR" in contents:
                print("⚠️  Unexpected messages found in log file")
            else:
                print("✅ No unexpected messages found (filtering works correctly)")
        else:
            print(f"❌ session.log was NOT created at {log_file}")
        
        # Close all handlers to release file handles
        for handler in logging.getLogger().handlers[:]:
            logging.getLogger().removeHandler(handler)
            handler.close()
        
        print("\n" + "=" * 60)
        print("Test complete!")

if __name__ == "__main__":
    test_session_logging()
