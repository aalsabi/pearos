// SPDX-License-Identifier: MIT
// Copyright 2026 PearOS contributors.
package main

import (
	"os"
	"strings"
	"testing"
)

func TestPlymouthKernelCommandLineIsOneArgument(t *testing.T) {
	args, ok := any(getPlymouthdArgs()).([]string)
	if !ok {
		t.Fatal("Plymouth launch must use an argument vector; splitting a quoted command string truncates the kernel command line")
	}
	if len(args) != 3 {
		t.Fatalf("expected three arguments, got %d", len(args))
	}
	cmdline, err := os.ReadFile("/proc/cmdline")
	if err != nil {
		t.Fatal(err)
	}
	expected := "--kernel-command-line=plymouth.use-simpledrm " + strings.TrimSpace(string(cmdline))
	if args[2] != expected {
		t.Fatal("kernel command line was split or shell quotes were added")
	}
}

func TestPlymouthPidMatchesSystemdPasswordForwarder(t *testing.T) {
 args:=getPlymouthdArgs()
 if args[1]!="--pid-file=/run/plymouth/pid" { t.Fatal("initrd PID file must match systemd's /run/plymouth/pid condition") }
}
