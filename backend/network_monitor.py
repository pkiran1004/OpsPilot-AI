import psutil
import socket


def get_network_info():
    interfaces = []
    addresses = psutil.net_if_addrs()
    stats = psutil.net_if_stats()

    for name, address_list in addresses.items():
        ipv4_addresses = [
            address.address
            for address in address_list
            if address.family == socket.AF_INET
        ]

        interface_stats = stats.get(name)

        interfaces.append({
            "interface": name,
            "ipv4_addresses": ipv4_addresses,
            "is_up": (
                interface_stats.isup
                if interface_stats else None
            ),
            "speed_mbps": (
                interface_stats.speed
                if interface_stats else None
            )
        })

    counters = psutil.net_io_counters()

    return {
        "interfaces": interfaces,
        "bytes_sent": counters.bytes_sent,
        "bytes_received": counters.bytes_recv,
        "packets_sent": counters.packets_sent,
        "packets_received": counters.packets_recv
    }


def main():
    print(get_network_info())


if __name__ == "__main__":
    main()