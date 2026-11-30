"""The purchasing puppet, run by the Pi command-line agent on a scripted or a Bedrock model.

The package imports nothing here: the extension runs ``python -m pi_puppet.tools`` for every
tool call, which must stay fast. Import ``pi_puppet.agent`` and ``pi_puppet.brain`` directly.
"""
