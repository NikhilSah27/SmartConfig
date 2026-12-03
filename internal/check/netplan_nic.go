//go:build linux

package check

import (
	"bytes"
	"net"
	"os"
	"path/filepath"
	"regexp"
	"strconv"
	"strings"

	"smartconfig/internal/fsutil"
)

func init() {
	rules = append(rules, Rule{"netplan-nic-missing", Blocker,
		`The generated network profile requires a different permanent MAC address
from the only interface carrying the default route. Check the match before
applying this network change over SSH.`})
}

var literalMACLine = regexp.MustCompile(`^\s*macaddress:\s*["']?([0-9A-Fa-f:]{17})["']?\s*(#.*)?$`)

// Limit the check to an existing networkd uplink. A syntactically valid
// match may describe an optional adapter or hardware that will arrive later.
func netplanNIC(in input, generated, machine string) []Finding {
	if !bytes.Contains(in.data, []byte("macaddress:")) {
		return nil
	}
	data := string(in.data)
	if strings.ContainsAny(data, "\\&*!|>{}[]%") || strings.Contains(data, "optional") || strings.Contains(data, "activation-mode") {
		return nil
	}
	if machine == "" {
		machine = "/"
	}
	nic, idx, actual := netplanDefaultNIC(machine)
	if nic == "" {
		return nil
	}

	networkDir := filepath.Join(generated, "run/systemd/network")
	files, err := filepath.Glob(filepath.Join(networkDir, "*.network"))
	if err != nil || len(files) != 1 || netplanOtherNetworkPolicy(machine, filepath.Base(files[0])) {
		return nil
	}
	// An unmanaged NIC or an unrelated profile is outside the rule.
	state, err := os.ReadFile(filepath.Join(machine, "run/systemd/netif/links", idx))
	if err != nil || !strings.Contains("\n"+string(state)+"\n", "\nNETWORK_FILE=/run/systemd/network/"+filepath.Base(files[0])+"\n") {
		return nil
	}
	conf, err := os.ReadFile(files[0])
	if err != nil {
		return nil
	}
	match := ""
	section := ""
	for _, line := range strings.Split(string(conf), "\n") {
		if strings.HasPrefix(line, "[") {
			section = line
		} else if section == "[Match]" && strings.HasPrefix(line, "PermanentMACAddress=") {
			match = strings.ToLower(strings.TrimPrefix(line, "PermanentMACAddress="))
		}
	}
	addr, err := net.ParseMAC(match)
	if err != nil || len(addr) != 6 || actual == addr.String() {
		return nil
	}

	line := 0
	for i, text := range strings.Split(data, "\n") {
		m := literalMACLine.FindStringSubmatch(text)
		if m != nil && strings.EqualFold(m[1], match) {
			if line != 0 {
				return nil
			}
			line = i + 1
		}
	}
	if line == 0 {
		return nil
	}
	return []Finding{{Rule: "netplan-nic-missing", Severity: Blocker, Line: line, Key: match,
		Text: "the network profile for " + nic + " requires a different permanent MAC address and cannot match the only interface carrying a default route"}}
}

// A native networkd profile can supersede the generated match or provide a
// fallback. Disregard only profiles restricted to device kinds ruled out by
// the wired, hardware-backed interface checks below.
func netplanOtherNetworkPolicy(root, profile string) bool {
	for _, dir := range []string{"etc/systemd/network", "run/systemd/network", "usr/local/lib/systemd/network", "usr/lib/systemd/network"} {
		base := filepath.Join(root, dir)
		entries, err := os.ReadDir(base)
		if os.IsNotExist(err) {
			continue
		}
		if err != nil {
			return true
		}
		for _, entry := range entries {
			name := entry.Name()
			if strings.HasSuffix(name, ".network.d") || name == "network.d" {
				dropins, err := os.ReadDir(filepath.Join(base, name))
				if err != nil || len(dropins) > 0 {
					return true
				}
			}
			if !strings.HasSuffix(name, ".network") || (name == profile && dir == "run/systemd/network") {
				continue
			}
			raw, _, err := fsutil.ReadWithMeta(filepath.Join(base, name))
			if err != nil || !netplanOtherDeviceKind(string(raw)) {
				return true
			}
		}
	}
	return false
}

func netplanOtherDeviceKind(raw string) bool {
	section := ""
	fields := make(map[string]string)
	for _, line := range strings.Split(raw, "\n") {
		line = strings.TrimSpace(line)
		switch {
		case line == "" || strings.HasPrefix(line, "#") || strings.HasPrefix(line, ";"):
			continue
		case strings.HasSuffix(line, "\\") || strings.HasPrefix(line, "."):
			return false
		case strings.HasPrefix(line, "["):
			section = line
		case section == "[Match]":
			key, value, ok := strings.Cut(line, "=")
			if !ok {
				return false
			}
			key = strings.TrimSpace(key)
			if _, exists := fields[key]; exists {
				return false
			}
			fields[key] = strings.TrimSpace(value)
		}
	}
	switch fields["Kind"] {
	case "sit", "veth", "bridge", "tun":
		return true
	}
	return fields["Type"] == "wlan"
}

func netplanDefaultNIC(root string) (name, idx, mac string) {
	base := filepath.Join(root, "sys/class/net")
	entries, err := os.ReadDir(base)
	if err != nil {
		return "", "", ""
	}
	for _, entry := range entries {
		if entry.Name() == "lo" {
			continue
		}
		if name != "" {
			return "", "", ""
		}
		name = entry.Name()
	}
	if name == "" {
		return "", "", ""
	}
	read := func(attr string) string {
		b, _ := os.ReadFile(filepath.Join(base, name, attr))
		return strings.TrimSpace(string(b))
	}
	// Virtual Ethernet and rewritten or random addresses cannot establish
	// the permanent address used by networkd's generated match.
	if st, err := os.Stat(filepath.Join(base, name, "device")); err != nil || !st.IsDir() || read("type") != "1" || read("addr_assign_type") != "0" {
		return "", "", ""
	}
	for _, attr := range []string{"phy80211", "wireless"} {
		if _, err := os.Stat(filepath.Join(base, name, attr)); !os.IsNotExist(err) {
			return "", "", ""
		}
	}
	idx = read("ifindex")
	index, err := strconv.Atoi(idx)
	if err != nil || index <= 0 || idx != strconv.Itoa(index) {
		return "", "", ""
	}
	addr, err := net.ParseMAC(read("address"))
	if err != nil || len(addr) != 6 {
		return "", "", ""
	}
	routes, err := os.ReadFile(filepath.Join(root, "proc/net/route"))
	if err != nil {
		return "", "", ""
	}
	for _, line := range strings.Split(string(routes), "\n") {
		f := strings.Fields(line)
		if len(f) < 8 || f[0] != name || f[1] != "00000000" || f[7] != "00000000" {
			continue
		}
		flags, err := strconv.ParseUint(f[3], 16, 32)
		if err == nil && flags&1 != 0 && flags&0x200 == 0 {
			return name, idx, addr.String()
		}
	}
	return "", "", ""
}
