export TERM=${TERM:-xterm}
python3 update.py && python3 -m bot
aria2c --enable-rpc --rpc-listen-all --rpc-listen-port=6800 --daemon &
