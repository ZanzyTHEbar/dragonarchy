package config

import (
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io"
	"math/big"
	"os"
	"path/filepath"
	"syscall"

	"github.com/savedra1/clipse/utils"
)

const imageOwnerMarker = "dragon-clipse-owned-images-v1\n"

// ownedImageDir is separate from the user's configured temp directory. Never
// adopt a pre-existing directory lacking the marker and private ownership.
func ownedImageDir() (string, error) {
	parent, err := filepath.EvalSymlinks(ClipseConfig.TempDirPath)
	if err != nil {
		return "", fmt.Errorf("resolve image directory: %w", err)
	}
	dir := filepath.Join(parent, ".dragon-clipse-images-v1")
	created := false
	if err := os.Mkdir(dir, 0700); err == nil {
		created = true
	} else if !os.IsExist(err) {
		return "", err
	}
	info, err := os.Lstat(dir)
	if err != nil {
		return "", err
	}
	st, ok := info.Sys().(*syscall.Stat_t)
	if !ok || !info.IsDir() || info.Mode()&os.ModeSymlink != 0 || info.Mode().Perm()&0077 != 0 || st.Uid != uint32(os.Getuid()) {
		return "", fmt.Errorf("image ownership directory is not private and user-owned")
	}
	marker := filepath.Join(dir, "owner")
	if created {
		if err := syncDirectory(parent); err != nil {
			return "", err
		}
		if err := writeImageRecord(marker, []byte(imageOwnerMarker)); err != nil {
			return "", fmt.Errorf("initialize image owner marker: %w", err)
		}
	} else {
		f, err := os.OpenFile(marker, os.O_RDONLY|syscall.O_NOFOLLOW, 0)
		if err != nil {
			return "", fmt.Errorf("image ownership directory is not recognized: %w", err)
		}
		markerInfo, statErr := f.Stat()
		content, readErr := io.ReadAll(io.LimitReader(f, int64(len(imageOwnerMarker)+1)))
		closeErr := f.Close()
		if statErr != nil || readErr != nil || closeErr != nil {
			return "", fmt.Errorf("cannot inspect image owner marker")
		}
		markerStat, ok := markerInfo.Sys().(*syscall.Stat_t)
		if !ok || !markerInfo.Mode().IsRegular() || markerInfo.Mode().Perm()&0077 != 0 || markerStat.Uid != uint32(os.Getuid()) || markerStat.Nlink != 1 || string(content) != imageOwnerMarker {
			return "", fmt.Errorf("image ownership marker is not recognized")
		}
	}
	return dir, nil
}

// Records are never overwritten or removed on a failed store. An incomplete
// prepared record is evidence to preserve, not proof that an image is owned.
func writeImageRecord(path string, content []byte) error {
	f, err := os.OpenFile(path, os.O_WRONLY|os.O_CREATE|os.O_EXCL|syscall.O_NOFOLLOW, 0600)
	if err != nil {
		return err
	}
	_, err = f.Write(content)
	if err == nil {
		err = f.Sync()
	}
	if closeErr := f.Close(); err == nil {
		err = closeErr
	}
	if err != nil {
		return err
	}
	return syncDirectory(filepath.Dir(path))
}

// Histories can share one image store. Take this after the history lock and
// keep it through publication, so another cooperating history cannot create
// a conflicting intent or pathname while a clear checks and removes images.
func imageStoreLock(dir string) (*os.File, error) {
	f, err := os.OpenFile(filepath.Join(dir, "store.lock"), os.O_RDWR|os.O_CREATE|syscall.O_NOFOLLOW, 0600)
	if err != nil {
		return nil, fmt.Errorf("open image store lock: %w", err)
	}
	info, err := f.Stat()
	if err == nil {
		st, ok := info.Sys().(*syscall.Stat_t)
		if !ok || !info.Mode().IsRegular() || info.Mode().Perm()&0077 != 0 || st.Uid != uint32(os.Getuid()) || st.Nlink != 1 {
			err = fmt.Errorf("image store lock is not a private regular file")
		}
	}
	if err == nil {
		err = syscall.Flock(int(f.Fd()), syscall.LOCK_EX)
	}
	if err != nil {
		f.Close()
		return nil, fmt.Errorf("lock image store: %w", err)
	}
	return f, nil
}

func imageStoreTransaction(change func(*ClipboardHistory, *os.File) (bool, error)) error {
	var storeLock *os.File
	defer func() {
		if storeLock != nil {
			unlockHistory(storeLock)
		}
	}()
	return historyTransactionFile(func(data *ClipboardHistory, history *os.File) (bool, error) {
		dir, err := ownedImageDir()
		if err != nil {
			return false, err
		}
		storeLock, err = imageStoreLock(dir)
		if err != nil {
			return false, err
		}
		return change(data, history)
	})
}

type historyGeneration struct {
	Version    int    `json:"version"`
	History    string `json:"history"`
	Device     uint64 `json:"device"`
	Inode      uint64 `json:"inode"`
	Generation string `json:"generation"`
}

// A random history token, the current history inode, and a private record are
// required together. A personal field or a reused history pathname alone is
// not adopted as evidence for removing orphaned images.
func imageHistoryGeneration(data *ClipboardHistory, history *os.File, create bool) (historyGeneration, error) {
	var binding historyGeneration
	path, err := historyPath()
	if err != nil {
		return binding, err
	}
	if err := sameHistory(path, history); err != nil {
		return binding, err
	}
	info, err := history.Stat()
	if err != nil {
		return binding, err
	}
	st, ok := info.Sys().(*syscall.Stat_t)
	if !ok || !info.Mode().IsRegular() || st.Uid != uint32(os.Getuid()) || st.Nlink != 1 {
		return binding, fmt.Errorf("history generation requires a single user-owned inode")
	}
	dir, err := ownedImageDir()
	if err != nil {
		return binding, err
	}
	if data.DragonGeneration == "" {
		if !create {
			return binding, fmt.Errorf("history generation is missing")
		}
		var nonce [16]byte
		if _, err := rand.Read(nonce[:]); err != nil {
			return binding, err
		}
		data.DragonGeneration = hex.EncodeToString(nonce[:])
		binding = historyGeneration{1, path, uint64(st.Dev), st.Ino, data.DragonGeneration}
		content, err := json.Marshal(binding)
		if err != nil {
			return binding, err
		}
		if err := writeImageRecord(filepath.Join(dir, "history-"+binding.Generation+".json"), content); err != nil {
			return binding, fmt.Errorf("record history generation: %w", err)
		}
		return binding, nil
	}
	expected := historyGeneration{1, path, uint64(st.Dev), st.Ino, data.DragonGeneration}
	if _, err := readPrivate(filepath.Join(dir, "history-"+expected.Generation+".json"), 64<<10, &binding); err != nil {
		return binding, fmt.Errorf("history generation is not recognized: %w", err)
	}
	if binding != expected {
		return binding, fmt.Errorf("history generation does not match this history inode")
	}
	return binding, nil
}

// StoreImage performs creation, provenance recording and history insertion
// while the history transaction lock is held. Anchoring the newly created
// inode prevents reuse from turning a later matching inode into ownership.
func StoreImage(imgData []byte, icon string) error {
	if uint64(len(imgData)) > 9999999999 {
		return fmt.Errorf("image exceeds the supported filename size")
	}
	// Publish the history generation first. If image creation then stops before
	// history insertion, its completed creation record can still be matched to
	// this exact history generation.
	if err := imageStoreTransaction(func(data *ClipboardHistory, history *os.File) (bool, error) {
		missing := data.DragonGeneration == ""
		_, err := imageHistoryGeneration(data, history, true)
		return missing && err == nil, err
	}); err != nil {
		return err
	}
	var storeID, storeDir string
	err := imageStoreTransaction(func(data *ClipboardHistory, historyFile *os.File) (bool, error) {
		binding, err := imageHistoryGeneration(data, historyFile, false)
		if err != nil {
			return false, err
		}
		dir, err := ownedImageDir()
		if err != nil {
			return false, err
		}
		var nonce [16]byte
		if _, err := rand.Read(nonce[:]); err != nil {
			return false, err
		}
		id := hex.EncodeToString(nonce[:])
		storeID, storeDir = id, dir
		number, err := rand.Int(rand.Reader, big.NewInt(10000000000))
		if err != nil {
			return false, err
		}
		name := fmt.Sprintf("%d-%d.png", len(imgData), number.Int64())
		path := filepath.Join(dir, name)
		anchor := filepath.Join(dir, "anchor-"+id)
		history, err := historyPath()
		if err != nil {
			return false, err
		}
		item := ClipboardItem{Value: fmt.Sprintf("%s %s", icon, name), Recorded: utils.GetTime(), FilePath: path}
		intent, err := json.Marshal(struct {
			Version int `json:"version"`
			History string `json:"history"`
			HistoryDevice uint64 `json:"historyDevice"`
			HistoryInode uint64 `json:"historyInode"`
			HistoryGeneration string `json:"historyGeneration"`
			Image string `json:"image"`
			Anchor string `json:"anchor"`
			Entry ClipboardItem `json:"entry"`
		}{2, history, binding.Device, binding.Inode, binding.Generation, path, anchor, item})
		if err != nil {
			return false, err
		}
		if err := writeImageRecord(filepath.Join(dir, "intent-"+id+".json"), intent); err != nil {
			return false, fmt.Errorf("record image intent: %w", err)
		}
		f, err := os.OpenFile(path, os.O_WRONLY|os.O_CREATE|os.O_EXCL|syscall.O_NOFOLLOW, 0600)
		if err != nil {
			return false, fmt.Errorf("create image; preserve intent %s: %w", id, err)
		}
		defer f.Close() // Keep the created inode alive through anchoring and verification.
		_, err = f.Write(imgData)
		if err == nil {
			err = f.Sync()
		}
		info, statErr := f.Stat()
		if err == nil {
			err = statErr
		}
		if err != nil {
			return false, fmt.Errorf("write image; preserve intent %s: %w", id, err)
		}
		if err := os.Link(path, anchor); err != nil {
			return false, fmt.Errorf("anchor image; preserve intent %s: %w", id, err)
		}
		imageInfo, imageErr := os.Lstat(path)
		anchorInfo, anchorErr := os.Lstat(anchor)
		if imageErr != nil || anchorErr != nil || !os.SameFile(info, imageInfo) || !os.SameFile(info, anchorInfo) {
			return false, fmt.Errorf("image identity changed; preserve intent %s and both paths", id)
		}
		linkedInfo, err := f.Stat()
		if err != nil {
			return false, fmt.Errorf("inspect anchored image; preserve intent %s: %w", id, err)
		}
		st, ok := linkedInfo.Sys().(*syscall.Stat_t)
		if !ok || !linkedInfo.Mode().IsRegular() || st.Uid != uint32(os.Getuid()) || st.Nlink != 2 {
			return false, fmt.Errorf("image identity is unsuitable; preserve intent %s", id)
		}
		if err := f.Close(); err != nil {
			return false, fmt.Errorf("close image; preserve intent %s: %w", id, err)
		}
		if err := syncDirectory(dir); err != nil {
			return false, fmt.Errorf("sync image; preserve intent %s: %w", id, err)
		}
		item = addItem(data, item)
		digest := sha256.Sum256(imgData)
		record, err := json.Marshal(struct {
			Version int `json:"version"`
			History string `json:"history"`
			HistoryDevice uint64 `json:"historyDevice"`
			HistoryInode uint64 `json:"historyInode"`
			HistoryGeneration string `json:"historyGeneration"`
			Image string `json:"image"`
			Anchor string `json:"anchor"`
			Device uint64 `json:"device"`
			Inode uint64 `json:"inode"`
			Size int64 `json:"size"`
			SHA256 string `json:"sha256"`
			ChangeSeconds int64 `json:"changeSeconds"`
			ChangeNanos int64 `json:"changeNanos"`
			Entry ClipboardItem `json:"entry"`
		}{2, history, binding.Device, binding.Inode, binding.Generation, path, anchor, uint64(st.Dev), st.Ino, int64(len(imgData)), hex.EncodeToString(digest[:]), st.Ctim.Sec, st.Ctim.Nsec, item})
		if err != nil {
			return false, err
		}
		if err := writeImageRecord(filepath.Join(dir, "created-"+id+".json"), record); err != nil {
			return false, fmt.Errorf("record image creation; preserve intent %s: %w", id, err)
		}
		return true, nil
	})
	if err != nil && storeID != "" {
		return fmt.Errorf("image store %s incomplete; preserve records in %s: %w", storeID, storeDir, err)
	}
	return err
}
