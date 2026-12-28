# Ableton Live 10.1.x Remote Script
from .LaunchControlRecMix import LaunchControlRecMix

def create_instance(c_instance):
    return LaunchControlRecMix(c_instance)
