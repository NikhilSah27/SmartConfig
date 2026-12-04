//go:build linux

package check

import (
	"context"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestNetplanSoleUplinkMAC(t *testing.T) {
	if _, err := os.Stat(netplanGenerate); os.IsNotExist(err) {
		t.Skip("netplan generator unavailable")
	}
	const path = "/etc/netplan/50-cloud-init.yaml"
	const mac = "52:54:00:12:34:56"
	const typo = "52:54:00:12:34:65"
	stock, err := os.ReadFile("../../eval/guest" + path)
	if err != nil {
		t.Fatal(err)
	}
	c := &Checks{Home: t.TempDir(), netplanRoot: t.TempDir()}
	write := func(p, body string) {
		t.Helper()
		dst := filepath.Join(c.netplanRoot, p)
		if err := os.MkdirAll(filepath.Dir(dst), 0755); err != nil {
			t.Fatal(err)
		}
		if err := os.WriteFile(dst, []byte(body), 0600); err != nil {
			t.Fatal(err)
		}
	}
	const nic = "sys/class/net/enp0s1/"
	write("sys/class/net/lo/type", "772")
	write(nic+"type", "1")
	write(nic+"address", mac)
	write(nic+"addr_assign_type", "0")
	write(nic+"ifindex", "2")
	write(nic+"device/uevent", "")
	write("proc/net/route", "Iface Destination Gateway Flags RefCnt Use Metric Mask MTU Window IRTT\nenp0s1 00000000 0202000A 0003 0 0 100 00000000 0 0 0\n")
	write("run/systemd/netif/links/2", "NETWORK_FILE=/run/systemd/network/10-netplan-enp0s1.network\n")
	bad := strings.Replace(string(stock), mac, typo, 1)
	check := func(name, data, want string) {
		t.Helper()
		r, err := c.Check(context.Background(), path, []byte(data))
		if err != nil || brief(r.Findings) != want {
			t.Fatalf("%s: findings %q; notes %v; error %v; want %q", name, brief(r.Findings), r.Notes, err, want)
		}
	}
	check("stock", string(stock), "")
	write("usr/lib/systemd/network/80-container-ve.network", "[Match]\nKind=veth\nName=ve-*\n")
	check("catalogue typo", bad, "6 netplan-nic-missing blocker")
	check("optional adapter", bad+"      optional: true\n", "")
	for _, network := range []string{
		"etc/systemd/network/10-netplan-enp0s1.network.d/90-match.conf",
		"run/systemd/network/80-fallback.network",
		"usr/lib/systemd/network/90-fallback.network",
	} {
		write(network, "[Match]\nPermanentMACAddress=\nPermanentMACAddress="+mac+"\n[Network]\nDHCP=yes\n")
		check("native networkd policy "+network, bad, "")
		if err := os.Remove(filepath.Join(c.netplanRoot, network)); err != nil {
			t.Fatal(err)
		}
	}
	write(nic+"addr_assign_type", "3")
	check("current address is overridden", bad, "")
	write(nic+"addr_assign_type", "0")
	write("sys/class/net/enp0s2/type", "1")
	check("alternative adapter", bad, "")
}
